"""Kennzahlen, Verdikt-Logik, Live-Rechnungen und Auswertung der vorgerechneten Studie.

Jede Zahl, die die App nennt, kommt aus (a) einer Live-Rechnung dieser Sitzung (R gepaarte Läufe, Zufalls-Seed sichtbar), (b) der eingefrorenen Studie
`slw_study.json` (10 gepaarte Läufe je Zelle, Erzeuger `slw_study.py`) oder (c) einer exakten Formel (`slw_exact.py`). Die Verdikte sind reine Funktionen:
sie bekommen Auswertungen, keine Zufalls-Seeds, und geben (Art, Text) zurück; die App ruft `st.<Art>(Text)`."""

import functools
from dataclasses import dataclass

import slw_constants as C
import slw_exact as X
import slw_model as M
import slw_sim as S
import slw_stats as T
import slw_study as ST

RULE_LABEL = {
    "random": "Zufall (exakt gerechnet)",
    "heads": "Nur Köpfe",
    "items": "Artikelzahl",
    "sigma": "Restarbeit mit Schätzfehler",
    "pooled": "Restarbeit (= gemeinsame Schlange)",
}
REF_POWER_OF_D = {"ratio_rho09": {10: 1.34, 50: 2.36, 200: 4.38}, "ratio_min": 1.22, "ratio_max": 10.27}   # README von power-of-d-demo, JSQ gegen gemeinsame Schlange
Z_LIMIT = 3.0               # „nicht zu unterscheiden“: Differenz höchstens 3 Standardfehler
RATIO_REL_SE_LIMIT = 0.10   # ein Verhältnis gilt als stabil messbar, wenn sein Standardfehler höchstens 10 % von ihm ist


def de(x: float, nd: int = 1) -> str:
    """Zahl mit deutschem Dezimalkomma."""
    return f"{x:.{nd}f}".replace(".", ",")


def pct(x: float, nd: int = 0) -> str:
    """Anteil (0 bis 1) als Prozentangabe mit Leerzeichen, z. B. „12 %“."""
    return f"{100.0 * x:.{nd}f} %".replace(".", ",")


@dataclass(frozen=True)
class Settings:
    model: str = C.DEFAULT_MODEL
    c: int = C.DEFAULT_C
    rho: float = C.DEFAULT_RHO
    seed: int = C.DEFAULT_SEED


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Studie lesen
# ---------------------------------------------------------------------------------------------------------------------------------------------
@functools.lru_cache(maxsize=1)
def study() -> dict:
    return ST.load()


def study_cell(section: str, model: str, c: int, rho: float):
    return study().get(section, {}).get(ST._key(model, c, rho))


def ms(x) -> tuple[float, float]:
    return T.mean(x), T.se(x)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Auswertung einer Zelle (Studie oder Live-Rechnung, gleiches Format)
# ---------------------------------------------------------------------------------------------------------------------------------------------
def ladder_summary(cell: dict) -> dict:
    """Köpfe, Artikelzahl, Restarbeit (= gemeinsame Schlange) und Wechseln einer Zelle; alle Differenzen gepaart über die Läufe."""
    heads, pooled = cell["heads"], cell["pooled"]
    out = {"model": cell["model"], "c": cell["c"], "rho": cell["rho"], "runs": cell["runs"], "n": cell["n"], "seeds": cell["seeds"]}
    out["heads"], out["pooled"] = ms(heads), ms(pooled)
    gap, gap_se = T.diff_mean_se(heads, pooled)
    out["gap"] = (gap, gap_se)
    out["gap_verdict"] = T.verdict_of_diff(gap, gap_se, Z_LIMIT)       # „schlechter“: Köpfe warten länger als die Restarbeit
    ratio, ratio_se = T.ratio_mean_se(heads, pooled)
    out["ratio"] = (ratio, ratio_se)
    out["ratio_stable"] = ratio == ratio and ratio_se == ratio_se and ratio_se <= RATIO_REL_SE_LIMIT * ratio
    out["regret"] = ms(cell["regret_heads"])
    out["p95_heads"], out["p95_pooled"] = T.mean(cell["p95_heads"]), T.mean(cell["p95_pooled"])
    out["items"] = None
    if "items" in cell:
        out["items"] = ms(cell["items"])
        d, s = T.diff_mean_se(cell["items"], heads)
        out["items_vs_heads"] = (d, s)
        out["items_verdict"] = T.verdict_of_diff(d, s, Z_LIMIT)          # „besser“: Artikelregel wartet kürzer als Köpfe
        out["items_closed"] = (-d / gap) if out["gap_verdict"] == "schlechter" and gap > 0 else None   # Anteil der Lücke Köpfe − gemeinsam, den sie schließt
        out["regret_items"] = ms(cell["regret_items"])
    out["jockey"] = {}
    for q, d in cell.get("jockey", {}).items():
        wd, ws = T.diff_mean_se(d["wait"], pooled)
        hd, hs = T.diff_mean_se(d["wait"], heads)
        out["jockey"][q] = {
            "wait": ms(d["wait"]), "vs_pooled": (wd, ws), "vs_pooled_verdict": T.verdict_of_diff(wd, ws, Z_LIMIT),
            "vs_heads": (hd, hs), "vs_heads_verdict": T.verdict_of_diff(hd, hs, Z_LIMIT),
            "p95": T.mean(d["p95"]), "p95_vs_pooled": T.mean(d["p95"]) / out["p95_pooled"] - 1.0 if out["p95_pooled"] else float("nan"),
            "moves": T.mean(d["moves"]),
            "closed": (-hd / gap) if out["gap_verdict"] == "schlechter" and gap > 0 else None,
        }
    return out


def noise_summary(cell: dict) -> dict:
    """Restarbeit mit Schätzfehler σ gegen Köpfe, Artikelzahl und gemeinsame Schlange (gepaart)."""
    out = {"model": cell["model"], "c": cell["c"], "rho": cell["rho"], "runs": cell["runs"], "n": cell["n"],
           "pooled": ms(cell["pooled"]), "heads": ms(cell["heads"]), "items": ms(cell["items"]) if cell["model"] != "exp" else None, "sigma": {}}
    for s, runs in cell["sigma"].items():
        d_p = T.diff_mean_se(runs, cell["pooled"])
        d_h = T.diff_mean_se(runs, cell["heads"])
        row = {"wait": ms(runs), "vs_pooled": d_p, "vs_heads": d_h, "vs_heads_verdict": T.verdict_of_diff(*d_h, Z_LIMIT),
               "excess_pct": (T.mean(runs) / T.mean(cell["pooled"]) - 1.0)}
        if out["items"] is not None:
            d_i = T.diff_mean_se(runs, cell["items"])
            row["vs_items"], row["vs_items_verdict"] = d_i, T.verdict_of_diff(*d_i, Z_LIMIT)
        out["sigma"][s] = row
    return out


def express_summary(entry: dict) -> dict:
    """Eine Express-Konfiguration (Studie: `std_*`/`tuned_*`; live: `measure_express_config`) gegen „Köpfe ohne Express“ auf denselben Ankünften."""
    runs = entry["runs"]
    base = entry["baseline"] if "baseline" in entry else None
    heads_wait = [r["heads_wait"] for r in runs] if "heads_wait" in runs[0] else [b["wait"] for b in base]
    heads_small = [r["heads_small"] for r in runs] if "heads_small" in runs[0] else [b["small"] for b in base]
    heads_large = [r["heads_large"] for r in runs] if "heads_large" in runs[0] else [b["large"] for b in base]
    wait = [r["wait"] for r in runs]
    d, s = T.diff_mean_se(wait, heads_wait)
    out = {"mode": entry["mode"], "k": entry["k"], "n_exp": entry["n_exp"], "runs": len(runs),
           "wait": ms(wait), "heads": ms(heads_wait), "vs_heads": (d, s), "verdict": T.verdict_of_diff(d, s, Z_LIMIT),
           "p95": T.mean([r["p95"] for r in runs]),
           "load_express": entry.get("load_express"), "load_normal": entry.get("load_normal"), "stable": entry.get("stable", True),
           "share_small": T.mean([r["share_small"] for r in runs])}
    if all(r["small"] is not None for r in runs):
        out["small"], out["heads_small"] = ms([r["small"] for r in runs]), ms(heads_small)
    if all(r["large"] is not None for r in runs):
        out["large"], out["heads_large"] = ms([r["large"] for r in runs]), ms(heads_large)
    return out


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Live-Rechnungen (kleine Filialen); Aufrufer cachen mit st.cache_data
# ---------------------------------------------------------------------------------------------------------------------------------------------
def live_ladder(settings: Settings, sigma: float | None = None) -> dict:
    """Reiter 1: Köpfe, Artikelzahl, gemeinsame Schlange (= Restarbeit) und optional Restarbeit mit Schätzfehler σ; LIVE_RUNS gepaarte Läufe."""
    cell = ST.measure_ladder_cell(settings.model, settings.c, settings.rho, runs=C.LIVE_RUNS, n=C.LIVE_N, seed0=settings.seed, jockey_qs=())
    res = {"ladder": ladder_summary(cell)}
    if sigma is not None:
        nc = ST.measure_noise_cell(settings.model, settings.c, settings.rho, runs=C.LIVE_RUNS, n=C.LIVE_N, seed0=settings.seed, sigmas=(sigma,))
        res["noise"] = noise_summary(nc)
    return res


def live_jockey(settings: Settings, qs: tuple = C.Q_STEPS[1:]) -> dict:
    """Reiter 2: Wechseln mit den Anteilen `qs` der aufmerksamen Kundschaft; q = 0 ist „nur Köpfe“ (niemand wechselt)."""
    cell = ST.measure_ladder_cell(settings.model, settings.c, settings.rho, runs=C.LIVE_RUNS, n=C.LIVE_N, seed0=settings.seed, jockey_qs=tuple(qs))
    return ladder_summary(cell)


def live_express(settings: Settings, mode: str, k: int, n_exp: int) -> dict:
    """Reiter 3: eine Express-Konfiguration; nur Warenkorb-Modelle (bei exponentieller Bedienzeit gibt es keine Körbe zu trennen)."""
    entry = ST.measure_express_config(settings.model, settings.c, settings.rho, mode, k, n_exp, runs=C.LIVE_RUNS, n=C.LIVE_N, seed0=settings.seed)
    entry["stable"] = ST.express_stable(settings.model, settings.rho, settings.c, k, n_exp, mode)
    if mode != "priority":
        entry["load_express"], entry["load_normal"] = X.express_loads(settings.model, settings.rho, settings.c, k, n_exp, strict=(mode == "strict"))
    else:
        entry["load_express"] = entry["load_normal"] = None
    return express_summary(entry)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Tabellen aus der Studie
# ---------------------------------------------------------------------------------------------------------------------------------------------
def linie_rows(model: str = "exp") -> list[dict]:
    """Köpfe gegen gemeinsame Schlange auf den Größen der Linie (Zeilen: Kassenzahl, Spalten: Last)."""
    rows = []
    for c in C.LINIE_C:
        for rho in C.RHOS:
            cell = study_cell("ladder", model, c, rho)
            if cell is None:
                continue
            s = ladder_summary(cell)
            rows.append({"c": c, "rho": rho, "ratio": s["ratio"], "ratio_stable": s["ratio_stable"], "heads": s["heads"], "pooled": s["pooled"],
                         "gap": s["gap"], "regret": s["regret"], "runs": s["runs"], "n": s["n"]})
    return rows


def items_rows(model: str) -> list[dict]:
    """Artikelzahl gegen Köpfe auf den Größen der Linie (nur Warenkorb-Modelle)."""
    rows = []
    for c in C.LINIE_C:
        for rho in C.RHOS:
            cell = study_cell("ladder", model, c, rho)
            if cell is None or "items" not in cell:
                continue
            rows.append(ladder_summary(cell))
    return rows


def tipping_rows(rho: float) -> list[dict]:
    """Langsamere Bediener (Modellannahme „Selbstbedienung“): Faktor f* auf die Bedienzeit, ab dem die gemeinsame Schlange nicht mehr kürzer wartet als
    (a) Zufallszuteilung (exakt, exponentiell) und (b) „nur Köpfe“ (aus der gemessenen mittleren Wartezeit der Studie, exponentiell, über Erlang C)."""
    rows = []
    for c in C.LINIE_C:
        f_rand = X.tipping_factor_vs_random(c, rho)
        row = {"c": c, "rho": rho, "vs_random": f_rand, "vs_random_rate_drop": 1.0 - 1.0 / f_rand}
        cell = study_cell("ladder", "exp", c, rho)
        if cell is not None:
            s = ladder_summary(cell)
            mean_s = M.get_model("exp").mean_s
            h, hs = s["heads"]
            row["vs_heads"] = X.tipping_factor_vs_wait(c, rho, h / mean_s)
            row["vs_heads_lo"] = X.tipping_factor_vs_wait(c, rho, max(h - hs, 0.0) / mean_s)
            row["vs_heads_hi"] = X.tipping_factor_vs_wait(c, rho, (h + hs) / mean_s)
            row["vs_heads_total"] = X.tipping_factor_vs_total(c, rho, h / mean_s + 1.0)
            row["ratio_stable"] = s["ratio_stable"]
        rows.append(row)
    return rows


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Handbeispiel: fünf Kunden, zwei Kassen (von Hand nachrechenbar)
# ---------------------------------------------------------------------------------------------------------------------------------------------
HAND_1 = ([0, 10, 20, 40, 45], [30, 2, 2, 2, 10])          # Ankunft in s, Artikel; Bedienzeit 20 s + 3 s je Artikel
HAND_2 = ([0, 60, 100], [30, 12, 1])


def handbeispiel(which: int = 1) -> dict:
    """Wartezeiten je Kunde bei zwei Kassen unter den Regeln Köpfe, Artikelzahl, gemeinsame Schlange (= Restarbeit) und Wechseln (alle aufmerksam).
    Gleichstände: kleinere Kassennummer."""
    arr, items = HAND_1 if which == 1 else HAND_2
    svc = [C.BASKET_S0 + C.BASKET_S1 * k for k in items]
    u = [0.0] * len(arr)
    return {
        "arr": arr, "items": items, "svc": svc,
        "Nur Köpfe": S.sim_lanes("heads", 2, arr, items, svc, u)[0],
        "Artikelzahl": S.sim_lanes("items", 2, arr, items, svc, u)[0],
        "Restarbeit (= gemeinsame Schlange)": S.sim_pooled(2, arr, svc),
        "Wechseln": S.sim_jockey(2, arr, svc, u, [True] * len(arr))[0],
    }


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Verdikte (rein: Auswertung rein, (Art, Text) raus)
# ---------------------------------------------------------------------------------------------------------------------------------------------
def source_text(s: dict, live: bool, seed: int | None = None) -> str:
    n = f"{s['n']:,}".replace(",", ".")
    if live:
        return f"live gerechnet: {s['runs']} gepaarte Läufe zu je {n} Kunden, Zufalls-Seed {seed}"
    return f"vorgerechnet: {s['runs']} gepaarte Läufe zu je {n} Kunden, Zufalls-Seeds {s['seeds'][0]} bis {s['seeds'][-1]}"


def verdict_heads(s: dict) -> tuple[str, str]:
    """Kernfrage Reiter 1: Was kostet es, nur die Köpfe zu sehen?"""
    h, p = s["heads"][0], s["pooled"][0]
    d, dse = s["gap"]
    if s["gap_verdict"] == "gleich":
        return "info", (f"Nur Köpfe: {de(h)} s, Restarbeit (= gemeinsame Schlange): {de(p)} s. Die Differenz {de(d)} ± {de(dse)} s ist bei {s['runs']} Läufen "
                        f"nicht von null zu unterscheiden (Grenze {de(Z_LIMIT, 0)} Standardfehler). Das gilt für diese Einstellung und diese Läufe, nicht allgemein.")
    if s["gap_verdict"] == "besser":
        return "warning", (f"Hier wartet „nur Köpfe“ ({de(h)} s) kürzer als die gemeinsame Schlange ({de(p)} s); das widerspricht der Theorie (die Restarbeit-Wahl ist "
                           "pfadweise die gemeinsame Schlange). Die Läufe sind zu kurz oder zu verrauscht; mehr Läufe oder ein anderer Zufalls-Seed prüfen.")
    ratio, rse = s["ratio"]
    ratio_text = f"Faktor {de(ratio, 2)}" if s["ratio_stable"] else f"Faktor {de(ratio, 2)} (grobe Schätzung, Standardfehler {de(rse, 2)})"
    return "info", (f"Wer nur die Köpfe sieht, wartet im Mittel **{de(h)} s**; wer die Restarbeit sieht, **{de(p)} s** (das ist die gemeinsame Schlange). "
                    f"Mehrwartezeit durch die fehlende Information: **{de(d)} ± {de(dse)} s**, {ratio_text}. "
                    f"{pct(s['regret'][0])} der Kundschaft hatte zum Ankunftszeitpunkt im Rückblick eine Schlange mit kürzerer Wartezeit.")


def verdict_items(s: dict) -> tuple[str, str]:
    """Reiter 1: Was bringt die Artikelzahl gegenüber „nur Köpfe“? Der Gegenfall (schlechter) ist so prominent wie der Gewinn."""
    if s["items"] is None:
        return "info", ("Bei exponentieller Bedienzeit sagt die Artikelzahl nichts über die Bedienzeit: die Artikelregel ist hier **per Konstruktion** dieselbe Regel "
                        "wie „nur Köpfe“ (eine Festlegung der Demo, keine Messung). Mit dem Warenkorb-Modell ist das anders.")
    i, h = s["items"][0], s["heads"][0]
    d, dse = s["items_vs_heads"]
    if s["items_verdict"] == "schlechter":
        return "warning", (f"**Gegenfall:** Die Artikelregel wartet im Mittel {de(i)} s, **mehr** als „nur Köpfe“ ({de(h)} s): {de(d)} ± {de(dse)} s. Sie zählt den Bedienten "
                           "voll mit; bei wenigen Kassen und hoher Last sagt die Artikelsumme zu wenig über die Restzeit (Deutung, nicht gemessen).")
    if s["items_verdict"] == "gleich":
        return "info", f"Die Artikelregel ({de(i)} s) ist von „nur Köpfe“ ({de(h)} s) nicht zu unterscheiden (Differenz {de(d)} ± {de(dse)} s)."
    closed = s["items_closed"]
    tail = f" Sie schließt {pct(closed)} der Lücke zwischen „nur Köpfe“ und der Restarbeit." if closed is not None else ""
    return "success", f"Die Artikelregel wartet im Mittel {de(i)} s, weniger als „nur Köpfe“ ({de(h)} s): {de(d)} ± {de(dse)} s.{tail}"


def verdict_noise(ns: dict) -> tuple[str, str]:
    """Reiter 1, Schätzfehler: ab welchem σ liegt die Wahl nach geschätzter Restarbeit über „nur Köpfe“?"""
    over = [s for s, r in ns["sigma"].items() if r["vs_heads_verdict"] == "schlechter"]
    parts = ", ".join(f"σ = {de(float(s), 1)}: {de(r['wait'][0])} s" for s, r in ns["sigma"].items())
    base = f"Gemeinsame Schlange {de(ns['pooled'][0])} s, nur Köpfe {de(ns['heads'][0])} s; Restarbeit mit Schätzfehler: {parts}."
    if over:
        return "warning", base + f" Schon bei σ = {de(float(over[0]), 1)} wartet die geschätzte Restarbeit **länger** als „nur Köpfe“: ein großer Sichtfehler macht die Information schlechter als gar keine („nur Köpfe“)."
    return "info", base + " Keines der gewählten σ liegt über „nur Köpfe“."


def verdict_jockey(s: dict, q: float) -> tuple[str, str]:
    """Kernfrage Reiter 2: Reicht Wechseln?"""
    if q == 0.0:
        return "info", "Anteil 0: niemand wechselt, das ist „nur Köpfe“."
    j = s["jockey"][str(q)]
    w, p, h = j["wait"][0], s["pooled"][0], s["heads"][0]
    dp, dpse = j["vs_pooled"]
    p95 = (f"Das 95-%-Quantil der Wartezeit (so lange wartet jeder zwanzigste Kunde mindestens): {de(j['p95'])} s beim Wechseln, {de(s['p95_pooled'])} s in der gemeinsamen Schlange, "
           f"{de(s['p95_heads'])} s bei „nur Köpfe“; je Kunde gibt es {de(j['moves'], 2)} Wechsel.")
    if j["vs_pooled_verdict"] == "gleich":
        return "success", (f"Mit Anteil {pct(q)} aufmerksamer Kundschaft wartet die Filiale im Mittel **{de(w)} s**, von der gemeinsamen Schlange ({de(p)} s) nicht zu unterscheiden "
                           f"(Differenz {de(dp)} ± {de(dpse)} s); „nur Köpfe“ wartet {de(h)} s. {p95}")
    closed = j["closed"]
    tail = f" Das schließt {pct(closed)} der Lücke zwischen „nur Köpfe“ und der gemeinsamen Schlange." if closed is not None else ""
    kind = "info"
    return kind, (f"Mit Anteil {pct(q)} aufmerksamer Kundschaft wartet die Filiale im Mittel {de(w)} s (gemeinsame Schlange {de(p)} s, nur Köpfe {de(h)} s; Differenz zur "
                  f"gemeinsamen Schlange {de(dp)} ± {de(dpse)} s).{tail} {p95}")


def verdict_express(e: dict) -> tuple[str, str]:
    """Kernfrage Reiter 3: Hilft eine Express-Kasse?"""
    mode_name = {"strict": "strikte Express-Kasse (Kleine nur dort)", "free": "freie Express-Kasse (Kleine überall, Große nicht in die Express-Kasse)",
                 "priority": "Vorfahrt für Kleine in einer gemeinsamen Schlange (ein anderes System)"}[e["mode"]]
    if not e["stable"]:
        ex = e["load_express"]
        nl = e["load_normal"]
        detail = []
        if ex is not None and ex >= ST.LOAD_LIMIT:
            detail.append(f"Express-Kasse {de(ex, 2)}")
        if nl is not None and nl >= ST.LOAD_LIMIT:
            detail.append(f"normale Kasse {de(nl, 2)}")
        return "error", (f"**Überlastet:** bei dieser Einstellung hat die {' und die '.join(detail)} eine Last von mindestens {de(ST.LOAD_LIMIT, 2)} je Kasse; "
                         "die Schlange wächst mit der Lauflänge, ein Mittelwert hängt nur an der Zahl simulierter Kunden und wird hier nicht als Ergebnis gelesen.")
    w, h = e["wait"][0], e["heads"][0]
    d, dse = e["vs_heads"]
    shift = ""
    if "small" in e and "large" in e:
        shift = (f" Die Wartezeit verschiebt sich: Kleine (bis {e['k']} Artikel) {de(e['small'][0])} s statt {de(e['heads_small'][0])} s, "
                 f"Große {de(e['large'][0])} s statt {de(e['heads_large'][0])} s.")
    head = f"{mode_name}: mittlere Wartezeit {de(w)} s gegen {de(h)} s bei „nur Köpfe“ ohne Express ({de(d)} ± {de(dse)} s)."
    if e["verdict"] == "besser":
        return "success", head + shift
    if e["verdict"] == "schlechter":
        return "warning", head + " **Schlechter** als gar keine Express-Kasse." + shift
    return "info", head + " Im Mittel nicht von „nur Köpfe“ zu unterscheiden." + shift


def verdict_tipping(rows: list[dict], rho: float) -> tuple[str, str]:
    """Die eine Zeile zu langsameren Bedienern (Selbstbedienung als Modellannahme, exponentielle Bedienzeit)."""
    rand = [r["vs_random_rate_drop"] for r in rows]
    heads = [(r["c"], r["vs_heads"]) for r in rows if "vs_heads" in r and r.get("ratio_stable")]
    text = (f"**Langsamere Bediener** (Modellannahme, kein Befund über Selbstbedienung im Feld; exponentielle Bedienzeit, Last {pct(rho)} bei der alten Bedienzeit): "
            f"Gegenüber Zufallszuteilung kippt die gemeinsame Schlange erst, wenn die Bedienrate um {de(100 * min(rand), 1)} % (c = {rows[0]['c']}) bis {de(100 * max(rand), 1)} % "
            f"(c = {rows[-1]['c']}) sinkt (exakt gerechnet). ")
    if heads:
        lo, hi = min(f for _, f in heads), max(f for _, f in heads)
        text += (f"Gegenüber „nur Köpfe“ (gemessen) kippt sie schon bei {de(100 * (lo - 1), 1)} bis {de(100 * (hi - 1), 1)} % längerer Bedienzeit "
                 f"(c = {', '.join(str(c) for c, _ in heads)}). ")
    text += "Die Wahlregeln bei gleichen Kassen vergleicht `power-of-d-demo`."
    return "info", text
