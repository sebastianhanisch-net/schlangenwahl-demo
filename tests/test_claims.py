"""Jede Zahl der README steht hier (DEMO-PLAYBOOK §4): Die erwarteten Werte sind als Zahlen hingeschrieben, werden aus der eingefrorenen Studie `slw_study.json` über dieselben
Auswertungsfunktionen wie in der App neu gerechnet (nie aus einem einzelnen Zufalls-Seed), und der Text der README muss die Zahl in genau dieser Schreibweise enthalten.

Die Studie hat zehn gepaarte Läufe je Zelle (Zufalls-Seeds 1000 bis 1009); Standardfehler sind aus den Läufen gerechnet. „Nicht zu unterscheiden“ heißt: Differenz höchstens 3 Standardfehler."""

from pathlib import Path

import pytest

import slw_constants as C
import slw_evaluation as ev
import slw_exact as X
import slw_model as M
import slw_study as ST

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
MODELS = ("exp", "ln10", "ln15")
de, pct = ev.de, ev.pct


def cell(model, c, rho):
    return ev.study_cell("ladder", model, c, rho)


def lad(model, c, rho):
    return ev.ladder_summary(cell(model, c, rho))


def all_ladder():
    return [(m, c, r, lad(m, c, r)) for m in MODELS for c in C.LINIE_C for r in C.RHOS if cell(m, c, r) is not None]


def ci(x, nd=1):
    return f"{de(x[0], nd)} ± {de(x[1], nd)}"


def in_readme(text):
    assert text in README, text


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Studie: Umfang (alle Aussagen über „Zellen“ beziehen sich darauf)
# ---------------------------------------------------------------------------------------------------------------------------------------------
def test_umfang_der_studie():
    data = ev.study()
    assert ST.RUNS == 10 and data["meta"]["runs"] == 10 and ST.MEASURE_SEED0 == 1000
    assert len(data["ladder"]) == 33 and len(data["noise"]) == 5 and len(data["express"]) == 8
    assert sum(1 for *_, s in all_ladder() if "jockey" in s and s["jockey"]) == 27
    for text in ("33 Zellen", "zehn gepaarte Läufe", "1000 bis 1009", "500, 501, 502"):
        in_readme(text)


def test_konstanten_der_readme():
    assert (C.EXP_MEAN_S, C.BASKET_S0, C.BASKET_S1, C.BASKET_CAP) == (60.0, 20.0, 3.0, 200)
    assert C.BASKET_PARAMS == {"ln10": (8.0, 1.0), "ln15": (5.0, 1.5)} and C.BURN_FRACTION == 0.10
    assert (C.C_MIN, C.C_MAX, C.DEFAULT_C, C.LINIE_C, C.RHOS) == (2, 12, 6, (4, 10, 50, 200), (0.8, 0.9, 0.95))
    assert (C.LIVE_RUNS, C.LIVE_N) == (4, 15000)
    for text in ("vier gepaarte Läufe zu je 15.000 Kunden", "Mittel 60 s", "20 s + 3 s je Artikel", "10 %", "c bis 12"):
        in_readme(text)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Modelle (aus der Verteilung gerechnet)
# ---------------------------------------------------------------------------------------------------------------------------------------------
def test_bedienzeitmodelle_mittel_und_variationskoeffizient():
    m10, m15, me = M.get_model("ln10"), M.get_model("ln15"), M.get_model("exp")
    assert m10.mean_s == pytest.approx(59.44, abs=0.005) and m10.cv2 == pytest.approx(0.70, abs=0.005) and m10.mean_items == pytest.approx(13.1, abs=0.05)
    assert m15.mean_s == pytest.approx(62.76, abs=0.005) and m15.cv2 == pytest.approx(1.69, abs=0.005) and m15.mean_items == pytest.approx(14.3, abs=0.05)
    assert me.mean_s == 60.0 and me.cv2 == 1.0
    for text in (f"{de(m10.mean_s)} s", de(m10.cv2, 2), de(m10.mean_items), f"{de(m15.mean_s)} s", de(m15.cv2, 2), de(m15.mean_items)):
        in_readme(text)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Reiter 1: was kostet „nur Köpfe“?
# ---------------------------------------------------------------------------------------------------------------------------------------------
def test_koepfe_warten_in_allen_zellen_laenger_als_die_gemeinsame_schlange():
    cells = all_ladder()
    assert len(cells) == 33
    assert sum(1 for *_, s in cells if s["gap_verdict"] == "schlechter") == 33
    ratios = sorted((s["ratio"][0], m, c, r, s["ratio_stable"]) for m, c, r, s in cells)
    assert ratios[0][0] == pytest.approx(1.05, abs=0.005) and ratios[0][1:4] == ("ln15", 4, 0.95)
    assert ratios[-1][0] == pytest.approx(8.10, abs=0.005) and ratios[-1][1:4] == ("ln10", 200, 0.8) and ratios[-1][4] is False
    in_readme("33 von 33 Zellen")
    in_readme(f"{de(ratios[0][0], 2)} (ln15, c = 4, Last 95 %)")
    in_readme(f"{de(ratios[-1][0], 2)} (ln10, c = 200, Last 80 %")


def test_verhaeltnis_waechst_mit_c_der_absolute_abstand_bei_exponentieller_bedienzeit_nicht():
    rows = {c: lad("exp", c, 0.9) for c in C.LINIE_C}
    ratio = [rows[c]["ratio"] for c in C.LINIE_C]
    gap = [rows[c]["gap"][0] for c in C.LINIE_C]
    assert [round(r[0], 2) for r in ratio] == [1.14, 1.37, 2.38, 3.97]
    assert [round(r[1], 2) for r in ratio] == [0.00, 0.01, 0.04, 0.08]
    assert [round(g, 1) for g in gap] == [16.2, 14.5, 5.9, 0.8]
    assert ratio[0][0] < ratio[1][0] < ratio[2][0] < ratio[3][0] and gap[0] > gap[1] > gap[2] > gap[3]
    for rho in (0.8, 0.95):                                    # auch bei Last 80 und 95 % sinkt der absolute Abstand ab c = 10 mit c
        g = [lad("exp", c_, rho)["gap"][0] for c_ in C.LINIE_C]
        assert g[1] > g[2] > g[3], rho
    in_readme(" / ".join(f"{de(r[0], 2)} ± {de(r[1], 2)}" for r in ratio))
    in_readme(" / ".join(de(g, 1) for g in gap) + " s")


def test_rueckblick_bessere_schlange():
    reg = [lad("exp", c, 0.9)["regret"][0] for c in C.LINIE_C]
    assert [round(100 * x) for x in reg] == [45, 44, 16, 2]
    in_readme(" / ".join(pct(x) for x in reg).replace(" %", "") + " %")
    allreg = [s["regret"][0] for *_, s in all_ladder()]
    assert round(100 * max(allreg)) == 59 and 100 * min(allreg) < 0.05
    in_readme(f"0 bis {pct(max(allreg))}")


def test_gemeinsame_schlange_stimmt_bei_exponentieller_bedienzeit_mit_erlang_c_ueberein():
    ok = 0
    zmax = 0.0
    for c in C.LINIE_C:
        for rho in C.RHOS:
            s = lad("exp", c, rho)
            exact = X.erlang_c_wq(c, X.lambda_of(rho, c, 60.0), 60.0)
            m, se = s["pooled"]
            z = abs(m - exact) / se
            zmax = max(zmax, z)
            ok += z <= 3.0
    assert ok == 12 and zmax == pytest.approx(2.48, abs=0.01)
    in_readme("12 von 12 Zellen")


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Reiter 1: Artikelzahl
# ---------------------------------------------------------------------------------------------------------------------------------------------
def _items_cells():
    return [(m, c, r, s) for m, c, r, s in all_ladder() if m != "exp"]


def test_artikelzahl_gegen_koepfe_zaehlung_und_gegenfaelle():
    cells = _items_cells()
    count = {v: sum(1 for *_, s in cells if s["items_verdict"] == v) for v in ("besser", "schlechter", "gleich")}
    assert len(cells) == 21 and count == {"besser": 15, "schlechter": 5, "gleich": 1}
    in_readme("in 15 von 21 Zellen besser, in 5 schlechter, in 1 bei zehn Läufen nicht zu unterscheiden")
    worse = sorted((m, c, r) for m, c, r, s in cells if s["items_verdict"] == "schlechter")
    assert worse == [("ln10", 4, 0.9), ("ln10", 4, 0.95), ("ln10", 10, 0.95), ("ln15", 4, 0.95), ("ln15", 10, 0.95)]
    same = [(m, c, r) for m, c, r, s in cells if s["items_verdict"] == "gleich"]
    assert same == [("ln15", 4, 0.9)]
    for m, c, r in worse:
        d = lad(m, c, r)["items_vs_heads"]
        in_readme(f"{m}, c = {c}, Last {round(100 * r)} %: +{ci(d)} s")
    d = lad("ln15", 4, 0.9)["items_vs_heads"]
    in_readme(f"ln15, c = 4, Last 90 %: +{ci(d)} s")
    # Köpfe 105,1 s, Artikelzahl 106,9 s (ln10, c = 4, Last 90 %)
    s = lad("ln10", 4, 0.9)
    in_readme(f"Köpfe {de(s['heads'][0])} s, Artikelzahl {de(s['items'][0])} s")
    assert (round(s["heads"][0], 1), round(s["items"][0], 1)) == (105.1, 106.9)


def test_artikelzahl_bei_vielen_kassen():
    big = [(m, c, r, s) for m, c, r, s in _items_cells() if c >= 50]
    assert len(big) == 9 and all(s["items_verdict"] == "besser" for *_, s in big)
    closed = sorted(s["items_closed"] for *_, s in big)
    assert round(100 * closed[0]) == 40 and round(100 * closed[-1]) == 82
    in_readme("in 9 von 9 Zellen mit 50 und 200 Kassen besser")
    in_readme(f"{round(100 * closed[0])} bis {round(100 * closed[-1])} % der Lücke")
    small = sorted(s["items_closed"] for m, c, r, s in _items_cells() if c <= 10 and r == 0.8)
    assert [round(100 * x) for x in small] == [16, 32, 45, 61]
    in_readme(f"{round(100 * small[0])} bis {round(100 * small[-1])} %")
    s = lad("ln10", 200, 0.8)
    assert s["gap"][0] == pytest.approx(0.015, abs=0.0005)
    in_readme(f"{de(s['gap'][0], 3)} s")


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Reiter 1: Schätzfehler
# ---------------------------------------------------------------------------------------------------------------------------------------------
def _noise():
    return {key: ev.noise_summary(cell_) for key, cell_ in ev.study()["noise"].items()}


def test_schaetzfehler_sigma():
    ns = _noise()
    assert sorted(ns) == ["ln10|10|0.9", "ln10|4|0.9", "ln10|50|0.9", "ln15|10|0.9", "ln15|4|0.9"]
    ex = {s: sorted(100 * n["sigma"][s]["excess_pct"] for n in ns.values()) for s in ("0.5", "1.0", "2.0", "4.0")}
    assert (round(ex["0.5"][0], 1), round(ex["0.5"][-1], 1)) == (0.6, 1.5)
    assert (round(ex["1.0"][0], 1), round(ex["1.0"][-1], 1)) == (2.9, 9.6)
    in_readme(f"+{de(ex['0.5'][0])} bis +{de(ex['0.5'][-1])} %")
    in_readme(f"+{de(ex['1.0'][0])} bis +{de(ex['1.0'][-1])} %")
    assert all(n["sigma"]["1.0"]["vs_heads_verdict"] == "besser" for n in ns.values())
    in_readme("σ = 1 liegt in allen 5 Zellen unter „nur Köpfe“")
    over2 = sorted(k for k, n in ns.items() if n["sigma"]["2.0"]["vs_heads_verdict"] == "schlechter")
    assert over2 == ["ln10|4|0.9"]
    n = ns["ln10|4|0.9"]
    in_readme(f"σ = 2 liegt bei ln10 und c = 4 über „nur Köpfe“: {de(n['sigma']['2.0']['wait'][0])} s gegen {de(n['heads'][0])} s")
    d = n["sigma"]["2.0"]["vs_heads"]
    in_readme(f"+{ci(d)} s")
    n15 = ns["ln15|4|0.9"]["sigma"]["2.0"]
    assert n15["vs_heads_verdict"] == "besser" and n15["vs_heads"][0] == pytest.approx(-1.78, abs=0.005)
    in_readme(f"bei ln15 und c = 4 noch darunter ({ci(n15['vs_heads'])} s)")
    over4 = sorted(k for k, n in ns.items() if n["sigma"]["4.0"]["vs_heads_verdict"] == "schlechter")
    assert over4 == ["ln10|10|0.9", "ln10|4|0.9", "ln15|10|0.9", "ln15|4|0.9"]
    in_readme("σ = 4 liegt in 4 von 5 Zellen über „nur Köpfe“ (nicht bei c = 50)")
    assert ns["ln10|50|0.9"]["sigma"]["4.0"]["vs_heads_verdict"] == "besser"


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Reiter 2: Wechseln
# ---------------------------------------------------------------------------------------------------------------------------------------------
def _jockey_cells():
    return [(m, c, r, s) for m, c, r, s in all_ladder() if s["jockey"]]


def test_wechseln_alle_aufmerksam_gleich_der_gemeinsamen_schlange():
    cells = _jockey_cells()
    assert len(cells) == 27
    assert all(s["jockey"]["1.0"]["vs_pooled_verdict"] == "gleich" for *_, s in cells)
    closed = [s["jockey"]["1.0"]["closed"] for *_, s in cells]
    assert round(100 * min(closed)) == 99 and round(100 * max(closed)) == 102
    in_readme("27 von 27 Zellen")
    in_readme(f"{round(100 * min(closed))} bis {round(100 * max(closed))} % der Lücke")
    s = lad("exp", 10, 0.9)
    exact = X.erlang_c_wq(10, X.lambda_of(0.9, 10, 60.0), 60.0)
    assert (round(s["heads"][0], 1), round(s["jockey"]["1.0"]["wait"][0], 1), round(s["pooled"][0], 1), round(exact, 1)) == (53.3, 38.8, 38.8, 40.1)
    in_readme(f"Köpfe {de(s['heads'][0])} s, Wechseln {de(s['jockey']['1.0']['wait'][0])} s, gemeinsame Schlange {de(s['pooled'][0])} s, Erlang C {de(exact)} s")


def test_wechseln_teilweise_aufmerksam_bei_vielen_kassen_hilft_kaum():
    """Anteil der Lücke zwischen „nur Köpfe“ und der gemeinsamen Schlange, die ein Anteil q schließt (Spannen über die 9 Zellen je Kassenzahl: 3 Modelle mal 3 Lasten)."""
    spans = {}
    for c in (4, 10, 50):
        for q in ("0.5", "0.75"):
            v = sorted(lad(m, c, r)["jockey"][q]["closed"] for m in MODELS for r in C.RHOS)
            spans[(c, q)] = (round(100 * v[0]), round(100 * v[-1]))
    assert spans == {(4, "0.5"): (39, 46), (4, "0.75"): (65, 72), (10, "0.5"): (21, 29), (10, "0.75"): (46, 54), (50, "0.5"): (7, 19), (50, "0.75"): (18, 36)}
    for (c, q), (lo, hi) in spans.items():
        in_readme(f"{lo} bis {hi} %")
    for q, vals in (("0.25", [22.3, 12.0, 4.0]), ("0.5", [46.3, 27.8, 10.5]), ("0.75", [71.6, 52.7, 23.9])):
        got = [round(100 * lad("exp", c, 0.9)["jockey"][q]["closed"], 1) for c in (4, 10, 50)]
        assert got == vals
    in_readme("46 / 28 / 10 %")
    in_readme("72 / 53 / 24 %")


def test_wechseln_quantil_und_wechsel_je_kunde():
    cells = _jockey_cells()
    moves = [s["jockey"]["1.0"]["moves"] for *_, s in cells]
    assert (round(min(moves), 2), round(max(moves), 2)) == (0.07, 0.43)
    in_readme(f"{de(min(moves), 2)} bis {de(max(moves), 2)} Wechsel je Kunde")
    big = [s for *_, s in cells if s["p95_pooled"] > 5.0]
    assert len(big) == 24
    p = [s["jockey"]["1.0"]["p95_vs_pooled"] for s in big]
    assert (round(100 * min(p)), round(100 * max(p))) == (-12, 39)
    in_readme(f"zwischen {de(100 * min(p), 0)} % und +{de(100 * max(p), 0)} %")
    in_readme("24 Zellen")
    small = [(m, c, r) for m, c, r, s in cells if s["p95_pooled"] <= 5.0]
    assert small == [("exp", 50, 0.8), ("ln10", 50, 0.8), ("ln15", 50, 0.8)]
    s = lad("exp", 10, 0.9)
    assert (round(s["p95_heads"]), round(s["p95_pooled"]), round(s["jockey"]["1.0"]["p95"])) == (226, 150, 179)
    in_readme(f"{de(s['p95_heads'], 0)} s bei „nur Köpfe“, {de(s['p95_pooled'], 0)} s in der gemeinsamen Schlange, {de(s['jockey']['1.0']['p95'], 0)} s beim Wechseln")


def test_handbeispiel_wechseln_gilt_im_mittel_nicht_je_kunde():
    hb = ev.handbeispiel(1)
    assert [round(x) for x in hb["Nur Köpfe"]] == [0, 0, 90, 0, 21] and round(sum(hb["Nur Köpfe"])) == 111
    assert [round(x) for x in hb["Restarbeit (= gemeinsame Schlange)"]] == [0, 0, 16, 22, 43] and round(sum(hb["Restarbeit (= gemeinsame Schlange)"])) == 81
    assert [round(x) for x in hb["Wechseln"]] == [0, 0, 16, 70, 17] and round(sum(hb["Wechseln"])) == 103
    for text in ("111 s", "81 s", "103 s", "70 s statt 22 s"):
        in_readme(text)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Reiter 3: Express-Spur
# ---------------------------------------------------------------------------------------------------------------------------------------------
def _express():
    return {key: {name: (ev.express_summary(e) if e else None) for name, e in cell_.items() if name.startswith(("std_", "tuned_"))} for key, cell_ in ev.study()["express"].items()}


def _count(rows, name):
    out = {"besser": 0, "schlechter": 0, "gleich": 0, "ueberlastet": 0}
    for r in rows.values():
        e = r[name]
        out["ueberlastet" if not e["stable"] else e["verdict"]] += 1
    return out


def test_express_zaehlung_je_art():
    rows = _express()
    assert len(rows) == 8
    assert _count(rows, "std_strict") == {"besser": 0, "schlechter": 0, "gleich": 0, "ueberlastet": 8}
    assert _count(rows, "tuned_strict") == {"besser": 0, "schlechter": 8, "gleich": 0, "ueberlastet": 0}
    assert _count(rows, "std_free") == {"besser": 3, "schlechter": 4, "gleich": 1, "ueberlastet": 0}
    assert _count(rows, "tuned_free") == {"besser": 7, "schlechter": 0, "gleich": 1, "ueberlastet": 0}
    assert _count(rows, "std_priority") == {"besser": 8, "schlechter": 0, "gleich": 0, "ueberlastet": 0}
    assert _count(rows, "tuned_priority") == {"besser": 8, "schlechter": 0, "gleich": 0, "ueberlastet": 0}
    for text in ("8 von 8 Zellen überlastet", "8 von 8 Zellen schlechter",
                 "3 besser, 4 schlechter, 1 nicht zu unterscheiden", "7 besser, 1 nicht zu unterscheiden", "8 von 8 Zellen besser"):
        in_readme(text)


def test_express_lasten_und_abstand_der_strikten_spur():
    rows = _express()
    loads = sorted(r["std_strict"]["load_express"] for r in rows.values())
    assert (round(loads[0], 2), round(loads[-1], 2)) == (1.08, 3.24)
    in_readme(f"Last der Express-Kasse {de(loads[0], 2)} bis {de(loads[-1], 2)}")
    d = sorted(r["tuned_strict"]["vs_heads"][0] for r in rows.values())
    assert (round(d[0], 1), round(d[-1], 1)) == (7.7, 65.4)
    in_readme(f"+{de(d[0])} bis +{de(d[-1])} s")
    for key, r in rows.items():                                     # abgestimmt: Lasten stabil
        assert r["tuned_strict"]["load_normal"] < ST.LOAD_LIMIT


def test_express_frei_umverteilung_und_relative_werte():
    rows = _express()
    e = rows["ln10|4|0.8"]["std_free"]
    assert e["verdict"] == "schlechter"
    assert (round(e["small"][0], 1), round(e["heads_small"][0], 1), round(e["large"][0], 1), round(e["heads_large"][0], 1), round(e["wait"][0], 1), round(e["heads"][0], 1)) == (31.4, 44.4, 77.3, 44.5, 49.4, 44.4)
    in_readme(f"Kleine {de(e['small'][0])} s statt {de(e['heads_small'][0])} s, Große {de(e['large'][0])} s statt {de(e['heads_large'][0])} s")
    in_readme(f"{de(e['wait'][0])} s statt {de(e['heads'][0])} s")
    rel_std = sorted(100 * r["std_free"]["vs_heads"][0] / r["std_free"]["heads"][0] for r in rows.values())
    rel_tuned = sorted(100 * r["tuned_free"]["vs_heads"][0] / r["tuned_free"]["heads"][0] for r in rows.values())
    assert (round(rel_std[0]), round(rel_std[-1])) == (-12, 11) and (round(rel_tuned[0]), round(rel_tuned[-1])) == (-20, 0)
    in_readme(f"von {de(rel_std[0], 0)} % bis +{de(rel_std[-1], 0)} %")
    in_readme(f"bis {de(rel_tuned[0], 0)} %")
    best = rows["ln15|4|0.9"]["tuned_free"]
    assert (best["k"], best["n_exp"]) == (30, 2)
    in_readme("Grenze 30 und zwei Express-Kassen")


def test_express_vorfahrt_ist_in_allen_zellen_staerker():
    rows = _express()
    rel = sorted(100 * r["std_priority"]["vs_heads"][0] / r["std_priority"]["heads"][0] for r in rows.values())
    rel_t = sorted(100 * r["tuned_priority"]["vs_heads"][0] / r["tuned_priority"]["heads"][0] for r in rows.values())
    assert (round(rel[0]), round(rel[-1])) == (-62, -38) and (round(rel_t[0]), round(rel_t[-1])) == (-64, -43)
    in_readme(f"{de(rel[0], 0)} % bis {de(rel[-1], 0)} %")
    in_readme(f"{de(rel_t[0], 0)} % bis {de(rel_t[-1], 0)} %")


def test_express_abstimmung_auf_getrennten_seeds():
    assert ST.TUNE_SEEDS == (500, 501, 502) and ST.MEASURE_SEED0 == 1000 and ST.EXPRESS_K_GRID == (3, 5, 10, 15, 20, 30) and ST.EXPRESS_STD_K == 10 and ST.EXPRESS_STD_N == 1
    assert ST.LOAD_LIMIT == 0.97 and ST.EXPRESS_N == 100_000 and ST.EXPRESS_TUNE_N == 60_000
    assert not set(ST.TUNE_SEEDS) & {ST.MEASURE_SEED0 + r for r in range(ST.RUNS)}
    for text in ("3, 5, 10, 15, 20 und 30", "0,97", "60.000", "100.000"):
        in_readme(text)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Langsamere Bediener (Modellannahme)
# ---------------------------------------------------------------------------------------------------------------------------------------------
def test_kipp_faktor_langsamere_bediener():
    drop09 = [100 * r["vs_random_rate_drop"] for r in ev.tipping_rows(0.9)]
    assert [round(x, 1) for x in drop09] == [7.4, 8.9, 9.8, 9.9]
    assert round(100 * (1 - 1 / X.tipping_factor_vs_random(2, 0.9)), 1) == 4.9
    in_readme(f"{de(drop09[0])} % (c = 4) bis {de(drop09[-1])} % (c = 200)")
    in_readme("4,9 % (c = 2)")
    heads09 = [100 * (r["vs_heads"] - 1) for r in ev.tipping_rows(0.9)]
    assert [round(x, 1) for x in heads09] == [0.8, 1.9, 3.9, 3.7]
    in_readme(f"{de(min(heads09))} bis {de(max(heads09))} %")
    allheads = [100 * (r["vs_heads"] - 1) for rho in C.RHOS for r in ev.tipping_rows(rho)]
    assert (round(min(allheads), 1), round(max(allheads), 1)) == (0.1, 7.2)
    in_readme(f"{de(min(allheads))} bis {de(max(allheads))} %")
    total = [100 * (r["vs_heads_total"] - 1) for rho in C.RHOS for r in ev.tipping_rows(rho)]
    assert (round(min(total), 2), round(max(total), 1)) == (0.04, 4.2)
    in_readme(f"{de(min(total), 2)} bis {de(max(total))} %")


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Nachrechnung der Linie
# ---------------------------------------------------------------------------------------------------------------------------------------------
def test_nachrechnung_der_linie_gegen_die_readme_von_power_of_d_demo():
    ref = ev.REF_POWER_OF_D["ratio_rho09"]
    assert ref == {10: 1.34, 50: 2.36, 200: 4.38}
    got = {c: lad("exp", c, 0.9)["ratio"] for c in (10, 50, 200)}
    assert [round(got[c][0], 2) for c in (10, 50, 200)] == [1.37, 2.38, 3.97]
    in_readme("1,34, 2,36 und 4,38")
    in_readme(f"{de(got[10][0], 2)} ± {de(got[10][1], 2)}")
    in_readme(f"{de(got[200][0], 2)} ± {de(got[200][1], 2)}")


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Sätze der Verdikte: jede Schwelle und jedes Vorzeichen an einer Zelle der Studie
# ---------------------------------------------------------------------------------------------------------------------------------------------
def test_verdikte_an_zellen_der_studie():
    kind, text = ev.verdict_heads(lad("exp", 10, 0.9))
    assert kind == "info" and "**53,3 s**" in text and "**38,8 s**" in text and "Faktor 1,37" in text
    kind, text = ev.verdict_items(lad("ln10", 4, 0.9))
    assert kind == "warning" and "**Gegenfall:**" in text
    kind, text = ev.verdict_items(lad("ln10", 50, 0.9))
    assert kind == "success" and "58 % der Lücke" in text
    kind, text = ev.verdict_jockey(lad("exp", 10, 0.9), 1.0)
    assert kind == "success" and "nicht zu unterscheiden" in text
    kind, text = ev.verdict_express(ev.express_summary(ev.study()["express"]["ln10|4|0.8"]["std_strict"]))
    assert kind == "error" and "Überlastet" in text
    kind, text = ev.verdict_express(ev.express_summary(ev.study()["express"]["ln10|4|0.8"]["std_free"]))
    assert kind == "warning" and "**Schlechter**" in text
    kind, text = ev.verdict_noise(ev.noise_summary(ev.study()["noise"]["ln10|4|0.9"]))
    assert kind == "warning" and "Schon bei σ = 2,0" in text


def test_aufhaenger_zahlen_wagen_mit_50_artikeln_gegen_vier_kleine():
    svc = lambda k: C.BASKET_S0 + C.BASKET_S1 * k      # noqa: E731
    assert svc(50) == 170.0 and 4 * svc(5) == 140.0
    in_readme("170 s")
    in_readme("140 s")


def test_faktoren_des_schaetzfehlers():
    import math
    assert round(math.exp(0.5), 2) == 1.65 and round(math.exp(4.0)) == 55
    in_readme("Faktor 1,65 je Standardabweichung")
    in_readme("Faktor 55")


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Nach der unabhängigen Aussagenprüfung: die eingeschränkten Formen der Aussagen (Zählung aus der Studie, nicht nur der Wortlaut)
# ---------------------------------------------------------------------------------------------------------------------------------------------
def test_abstand_wachstum_in_allen_9_reihen_und_abstand_sinkt_erst_ab_c_10():
    rows = {}
    for m in MODELS:
        for r in C.RHOS:
            cs = [c for c in C.LINIE_C if cell(m, c, r) is not None]
            rows[(m, r)] = ([lad(m, c, r)["ratio"][0] for c in cs], [lad(m, c, r)["gap"][0] for c in cs])
    assert len(rows) == 9
    assert all(all(a < b for a, b in zip(ratio, ratio[1:])) for ratio, _ in rows.values())             # Verhältnis wächst in 9 von 9 Reihen
    assert all(all(a > b for a, b in zip(gap[1:], gap[2:])) for _, gap in rows.values())               # Abstand sinkt ab c = 10 in 9 von 9 Reihen
    rising = sorted(k for k, (_, gap) in rows.items() if gap[1] > gap[0])                              # von c = 4 auf 10 steigt er hier
    assert rising == [("exp", 0.95), ("ln10", 0.9), ("ln10", 0.95), ("ln15", 0.95)] and all(r >= 0.9 for _, r in rising)
    in_readme("in allen 9 Reihen aus Modell und Last")
    in_readme("der absolute Abstand sinkt für c ≥ 10")
    in_readme("von c = 4 auf 10 steigt er in 4 von 9 Reihen leicht, alle bei Last 90 oder 95 %")


def test_zelle_ln15_c4_last90_ist_nicht_erkannt_nicht_gleich():
    assert [(m, c, r) for m, c, r, s in _items_cells() if s["items_verdict"] == "gleich"] == [("ln15", 4, 0.9)]
    in_readme("in 1 bei zehn Läufen nicht zu unterscheiden")
    in_readme("„nicht zu unterscheiden“ heißt „nicht erkannt“, nicht „gleich“")


def test_wechseln_gleichheit_nur_bei_q_100_und_text_der_app_nennt_die_bedingung():
    cells = _jockey_cells()
    for q in ("0.25", "0.5", "0.75"):                          # kleineres q schließt die Lücke nirgends vollständig (höchstens 72 % bei q = 75 %)
        assert max(s["jockey"][q]["closed"] for *_, s in cells) < 0.75
    assert min(s["jockey"]["1.0"]["closed"] for *_, s in cells) > 0.98
    app_src = (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")
    assert "Wenn alle aufmerksam sind (q = 100 %), stellt das Wechseln die mittlere Wartezeit" in app_src
    assert "Bei 50 Kassen schließt q = 50 % nur 7 bis 19 % und q = 75 % 18 bis 36 %" in app_src
    in_readme("**Bei 50 Kassen hilft Wechseln erst bei sehr hohem Anteil:**")
    in_readme("(bei 200 Kassen nicht gemessen)")
    assert all(c < 200 for c, *_ in [(c, m, r) for m, c, r, s in _jockey_cells()])                       # Wechseln ist bei c = 200 nicht gemessen


def test_verdikt_schaetzfehler_sagt_schlechter_als_nur_koepfe_nicht_wertlos():
    kind, text = ev.verdict_noise(ev.noise_summary(ev.study()["noise"]["ln10|4|0.9"]))
    assert kind == "warning" and "wertlos" not in text and "schlechter als gar keine („nur Köpfe“)" in text
    s = ev.noise_summary(ev.study()["noise"]["ln10|50|0.9"])                 # bei c = 50 liegt sogar σ = 4 noch unter „nur Köpfe“: „wertlos“ wäre dort falsch
    assert s["sigma"]["4.0"]["vs_heads_verdict"] == "besser"


def test_preset_hilfe_nennt_die_groessen_der_linie_richtig():
    help_text = C.PRESET_HELP["Filiale mit 10 Kassen"]
    assert C.LINIE_C == (4, 10, 50, 200) and min(C.LINIE_C) == 4
    assert "kleinste Größe" not in help_text and "(4, 10, 50, 200)" in help_text and 10 in C.LINIE_C


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Nach dem Schreiben der Erklärseite (2026-12-07): Lücken der README geschlossen, nur Aussagen, die der Code und die Studie hergeben
# ---------------------------------------------------------------------------------------------------------------------------------------------
def _signed(x, nd=1):
    s = de(x, nd)
    return "+" + s if x > 0 and not s.startswith("-") else s


def test_warenkorbverteilung_offene_raender_und_normierung():
    import math
    from slw_texts import RAND_MARKDOWN

    def phi(z):
        return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))
    for name, (med, sg) in C.BASKET_PARAMS.items():
        mu = math.log(med)
        _, p = M.basket_pmf(med, sg)
        raw = []
        for k in range(1, C.BASKET_CAP + 1):
            lo = 0.0 if k == 1 else phi((math.log(k - 0.5) - mu) / sg)
            hi = 1.0 if k == C.BASKET_CAP else phi((math.log(k + 0.5) - mu) / sg)
            raw.append(hi - lo)
        assert abs(math.fsum(raw) - 1.0) < 1e-12, name                       # mit offenen Rändern ist die Summe schon 1: die Normierung gleicht nur Rundung aus
        assert max(abs(a - b) for a, b in zip(raw, p)) < 1e-12, name
        assert abs(p[0] - phi((math.log(1.5) - mu) / sg)) < 1e-12 and abs(p[-1] - (1.0 - phi((math.log(199.5) - mu) / sg))) < 1e-12
    for text in ("P(K = 1) = Φ((ln 1,5 − μ)/s)", "P(K = 200) = 1 − Φ((ln 199,5 − μ)/s)", "Abweichung unter 1e-12"):
        assert text in RAND_MARKDOWN
    in_readme(RAND_MARKDOWN)


def test_lauflaenge_der_studie_und_stabilitaet_der_verhaeltnisse():
    data = ev.study()
    assert {c["n"] for c in data["ladder"].values() if c["c"] <= 10} == {200_000} and {c["n"] for c in data["ladder"].values() if c["c"] >= 50} == {300_000}
    assert {c["n"] for c in data["noise"].values()} == {150_000} and {c["n"] for c in data["express"].values()} == {ST.EXPRESS_N}
    assert ST.ladder_n(4) == 200_000 and ST.ladder_n(50) == 300_000 and ST.noise_n(4) == 150_000 and ST.EXPRESS_TUNE_N == 60_000
    unstable = [(m, c, r) for m, c, r, s in all_ladder() if not s["ratio_stable"]]
    assert unstable == [("ln10", 200, 0.8)] and len(all_ladder()) == 33 and ev.RATIO_REL_SE_LIMIT == 0.10
    assert not [1 for m, c, r, s in all_ladder() if m == "ln15" and c == 200]
    for text in ("Leiter 200.000 bei c = 4 und 10, 300.000 bei c = 50 und 200", "Schätzfehler 150.000 in allen fünf Zellen", "Express 100.000 (Abstimmung 60.000)",
                 "in 32 von 33 Zellen der Leiter stabil messbar", "nur bei ln10, c = 200, Last 80 % nicht", "ln15 bei c = 200 ist nicht gemessen"):
        in_readme(text)


def test_regel_drei_standardfehler_ist_eine_festlegung():
    import slw_stats as T
    assert ev.Z_LIMIT == 3.0 and T.verdict_of_diff(3.0, 1.0, ev.Z_LIMIT) == "gleich" and T.verdict_of_diff(3.01, 1.0, ev.Z_LIMIT) == "schlechter"
    for text in ("**Festlegung der Demo**", "kein Fehlerniveau", "keine Korrektur für die vielen Vergleiche"):
        in_readme(text)


def test_kipp_faktor_zwei_masse_gleiches_f_und_feste_ankunftsrate():
    rows = ev.tipping_rows(0.9)
    f = [r["vs_random"] for r in rows]
    assert [round(100 * (x - 1), 1) for x in f] == [8.0, 9.8, 10.8, 11.0]
    assert [round(100 * (1 - 1 / x), 1) for x in f] == [7.4, 8.9, 9.8, 9.9]
    for c, x in zip(C.LINIE_C, f):
        assert x * 0.9 < 1.0                                                   # die Last der gemeinsamen Schlange steigt auf f·ρ und bleibt unter 1
        lam = 0.9 * c / 1.0                                                    # gleiche Ankunftsrate wie bei der ursprünglichen Bedienzeit 1 (E[S] = 1)
        assert X.erlang_c_wq(c, lam, x) == pytest.approx(X.mm1_wq(0.9, 1.0), rel=1e-9)
    in_readme("8,0 % (c = 4) bis 11,0 % (c = 200) längere Bedienzeit")
    for r in rows:                                                             # Gesamtzeit: Wartezeit plus f·E[S] gegen Wartezeit von „nur Köpfe“ plus E[S]
        s = ev.ladder_summary(ev.study_cell("ladder", "exp", r["c"], 0.9))
        lam = 0.9 * r["c"]
        f_tot = r["vs_heads_total"]
        assert X.erlang_c_wq(r["c"], lam, f_tot) + f_tot == pytest.approx(s["heads"][0] / 60.0 + 1.0, rel=1e-9)
        assert X.erlang_c_wq(r["c"], lam, r["vs_heads"]) == pytest.approx(s["heads"][0] / 60.0, rel=1e-9)
    for text in ("Es ist derselbe Kipp-Faktor f\\* auf die Bedienzeit, bei gleicher Ankunftsrate λ", "Der Rückgang der Bedienrate ist 1 − 1/f\\*, die längere Bedienzeit f\\* − 1",
                 "die exakte M/M/1-Wartezeit je Kasse", "Wartezeit plus Bedienzeit f\\*·E[S] der gemeinsamen Schlange gegen Wartezeit plus E[S] bei „nur Köpfe“"):
        in_readme(text)


def test_handbeispiel_tabelle_steht_in_der_readme():
    hb = ev.handbeispiel(1)
    names = ("Nur Köpfe", "Artikelzahl", "Restarbeit (= gemeinsame Schlange)", "Wechseln")
    for i in range(5):
        in_readme(f"| {i + 1} | {hb['arr'][i]} | {hb['items'][i]} | {int(hb['svc'][i])} | " + " | ".join(str(int(round(hb[n][i]))) for n in names) + " |")
    in_readme("| Summe | | | | " + " | ".join(str(int(round(sum(hb[n])))) for n in names) + " |")
    assert [int(round(sum(hb[n]))) for n in names] == [111, 81, 81, 103]
    assert hb["Restarbeit (= gemeinsame Schlange)"][3] == 22 and hb["Wechseln"][3] == 70
    in_readme("70 s statt 22 s (22 s sind die Wartezeit desselben Kunden in der gemeinsamen Schlange)")


def test_schaetzfehler_tabelle_der_fuenf_zellen_steht_in_der_readme():
    assert list(ST.NOISE_CELLS) == [("ln10", 4), ("ln10", 10), ("ln10", 50), ("ln15", 4), ("ln15", 10)] and ST.NOISE_RHO == 0.9
    over4 = []
    for model, c in ST.NOISE_CELLS:
        ns = ev.noise_summary(ev.study_cell("noise", model, c, ST.NOISE_RHO))
        cells = []
        for s in ("0.5", "1.0", "2.0", "4.0"):
            r = ns["sigma"][s]
            txt = f"{de(r['wait'][0])} ({_signed(r['vs_heads'][0])} ± {de(r['vs_heads'][1])})"
            cells.append(f"**{txt}**" if r["vs_heads_verdict"] == "schlechter" else txt)
        in_readme(f"| {model}, c = {c} | {ci(ns['pooled'])} | {ci(ns['heads'])} | " + " | ".join(cells) + " |")
        if ns["sigma"]["4.0"]["vs_heads_verdict"] == "schlechter":
            over4.append((model, c))
    assert len(over4) == 4 and ("ln10", 50) not in over4                          # „σ = 4 liegt in 4 von 5 Zellen über ‚nur Köpfe‘“
    wait4 = [round(ev.noise_summary(ev.study_cell("noise", m, c, ST.NOISE_RHO))["sigma"]["4.0"]["wait"][0], 1) for m, c in ST.NOISE_CELLS]
    assert wait4 == [119.5, 46.9, 6.4, 192.4, 73.3]
    in_readme("zehn gepaarte Läufe zu 150.000 Kunden")


def test_grenzfaelle_der_zaehlung_15_5_1_mit_standardfehlern():
    z = {}
    for m, c, r in (("ln15", 4, 0.9), ("ln15", 10, 0.95)):
        s = lad(m, c, r)
        d, se = s["items_vs_heads"]
        z[(m, c, r)] = (abs(d) / se, s["items_verdict"])
    assert round(z[("ln15", 4, 0.9)][0], 1) == 1.7 and z[("ln15", 4, 0.9)][1] == "gleich"
    assert round(z[("ln15", 10, 0.95)][0], 1) == 3.2 and z[("ln15", 10, 0.95)][1] == "schlechter" and ev.Z_LIMIT == 3.0
    in_readme("ln15, c = 4, Last 90 % liegt bei 1,7 Standardfehlern (gezählt als nicht zu unterscheiden)")
    in_readme("ln15, c = 10, Last 95 % bei 3,2 Standardfehlern (gezählt als schlechter)")
    in_readme("(nicht nachgerechnet)")


def test_vorfahrt_standard_und_abgestimmt_sind_definiert():
    rows = ev.study()["express"]
    for cell_ in rows.values():
        assert (cell_["std_priority"]["k"], cell_["std_priority"]["n_exp"]) == (ST.EXPRESS_STD_K, 1)
        assert cell_["tuned_priority"]["k"] in ST.EXPRESS_K_GRID
    assert ST.EXPRESS_STD_K == 10 and ST.EXPRESS_K_GRID == (3, 5, 10, 15, 20, 30) and ST.TUNE_SEEDS == (500, 501, 502)
    for text in ("Bei der **Vorfahrt** (eine gemeinsame Schlange, keine eigenen Express-Kassen) heißt „Standard“: Grenze 10 Artikel", "Standard (Grenze 10 Artikel) -62 % bis -38 %",
                 "abgestimmt (Grenze aus 3, 5, 10, 15, 20 und 30, auf getrennten Zufalls-Seeds gewählt) -64 % bis -43 %", "die Zeile trennt sie nicht"):
        in_readme(text)
    base = rows["ln10|4|0.8"]["baseline"]                                       # die gemeinsame Schlange ohne Vorfahrt liegt in der Studie, die App zeigt sie
    assert "pooled" in base and "heads" in base


def test_express_standardwerte_stehen_in_der_befundzeile():
    assert ST.EXPRESS_STD_K == 10 and ST.EXPRESS_STD_N == 1
    in_readme("**Strikt** (Kleine nur an die Express-Kasse), Standardwerte (Grenze 10 Artikel, eine Express-Kasse): in 8 von 8 Zellen überlastet")


def test_wechseln_bei_50_kassen_gemessene_anteile_und_formulierung_ohne_fast_alle_als_befund():
    spans = {}
    for q in ("0.25", "0.5", "0.75", "1.0"):
        v = [lad(m, 50, r)["jockey"][q]["closed"] for m in MODELS for r in C.RHOS]
        spans[q] = (round(100 * min(v)), round(100 * max(v)))
    assert spans == {"0.25": (3, 7), "0.5": (7, 19), "0.75": (18, 36), "1.0": (100, 100)}
    in_readme("q = 75 % schließt 18 bis 36 % der Lücke, q = 100 % (alle aufmerksam) 100 % (gerundet, in allen 9 Zellen)")
    in_readme("gemessen sind nur q = 25, 50, 75 und 100 %")
    assert "wenn fast alle wechseln" not in README


def test_fragetitel_und_formulierungen_der_readme():
    assert "| Was kostet Wechseln bei den langen Wartezeiten? |" in README and "Und die Reihenfolge, der Preis des Wechselns?" not in README
    assert "die Größenordnung stimmt" not in README and "ein Urteil „stimmt“ oder „weicht ab“ gibt es nicht" in README
    assert "Lauf für Lauf** (geprüft nur für c = 1, 2, 3 und 5" in README
    oracle = (Path(__file__).resolve().parent / "test_oracle_schlangenwahl.py").read_text(encoding="utf-8")
    assert '@pytest.mark.parametrize("c", [1, 2, 3, 5])\ndef test_restarbeit_ist_die_gemeinsame_schlange_lauf_fuer_lauf' in oracle


def test_keine_autorensprache_in_readme_und_app():
    root = Path(__file__).resolve().parent.parent
    for name in ("README.md", "app.py", "slw_constants.py", "slw_texts.py"):
        text = (root / name).read_text(encoding="utf-8")
        for bad in ("gegenüber dem Plan", "Größen der Linie", "Nachrechnung der Linie", "Korrekturen gegenüber"):
            assert bad not in text, (name, bad)


def test_begriffe_und_symbole_der_demo_stehen_in_der_readme():
    from slw_texts import BEGRIFFE_MARKDOWN, SYMBOLE_MARKDOWN
    in_readme(BEGRIFFE_MARKDOWN)
    in_readme(SYMBOLE_MARKDOWN)
    for begriff in ("Köpfe", "Lücke", "Kipp-Faktor", "Zähleinheit", "Last je Kasse", "Auslastung", "zufällige Zuteilung", "workload", "Prioritätsregel"):
        assert begriff in BEGRIFFE_MARKDOWN, begriff
    assert ST.RUNS == 10 and C.BURN_FRACTION == 0.10                           # „zehn gepaarte Läufe“ und „10 %“ stehen im Text der Begriffe


def test_quellen_mit_titel_fundstelle_und_lesestufe_stehen_gleich_in_readme_und_app():
    # Fundstellen und Zahlen stammen aus den Quellenberichten des Zuschnitts (Stand 2026-12-07), nicht aus dem Code; hier steht, was README und App wörtlich enthalten müssen.
    from slw_texts import ASSUMPTIONS_MARKDOWN as T
    in_readme(T[T.index("**Quellen**"):])
    quellen = T[T.index("**Quellen**"):]
    erwartet = (
        "Management Science 64(1):453–473, doi 10.1287/mnsc.2016.2610",                  # Shunko, Niederhoff, Rosokha
        "„Replication Report for ‚Humans Are Not Machines‘“, 5 Seiten",                    # Replikation: Titel und Umfang
        "Antwort der Originalautoren vom 11.06.2022 (3 Seiten)",
        "p = 0,027 bei 113 Teilnehmenden", "(246 und 252 Teilnehmende in der Analyse) p = 0,444 und p = 0,430",
        "Management Science 64(7):3055–3075, doi 10.1287/mnsc.2017.2781",                # Wang, Zhou
        "Operations Research 35(6):906–909, doi 10.1287/opre.35.6.906",                  # Rothkopf, Rech
        "Operations Research 34(1):55–62, doi 10.1287/opre.34.1.55",                     # Whitt
        "Journal of Applied Probability 15:406–413",                                     # Weber 1978, nur Suchtreffer
        "ISBN 978-1-4020-7203-1, doi 10.1007/978-1-4615-0359-0", "S. 117 bis 119",       # Hassin, Haviv
        "Econometrica 37(1):15–24",                                                      # Naor
        "arXiv 2402.11061 (Fassung v5)",                                                 # Disney nur über den Überblick
        "Journal of Applied Business Research 33(4):765–772, doi 10.19030/jabr.v33i4.9998",   # Kwak
    )
    for s in erwartet:
        assert s in quellen, s
    # Lesestufe ehrlich: Volltext nur für Replikationsbericht und Antwort; Disney nur Sekundärquelle; Lehrbuchwissen ohne Fundstelle bleibt so benannt
    assert quellen.count("Lesestufe") >= 9 and "Lesestufe: nur Sekundärquelle" in quellen
    assert quellen.count("im Volltext") == 1 and "Lesestufe: Bericht und Antwort im Volltext" in quellen
    assert "Disney (1970):** Titel und Fundstelle nicht geprüft" in quellen
    assert "Erlang C, Pollaczek-Chintschin, Kiefer-Wolfowitz:** Fundstelle nicht geprüft" in quellen
    # der alte Halbsatz ohne Beleg ist weg
    assert "mit zwei Replikationen, die den Befund nicht bestätigten" not in README
    assert "nur als Kurzfassung" not in README and "nur über einen Überblick" not in README
    # „kein signifikanter Unterschied“ heißt hier p über 0,05; das Original liegt darunter
    assert 0.027 < 0.05 < 0.430 < 0.444
