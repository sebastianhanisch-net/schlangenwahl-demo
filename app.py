"""Welche Kasse, wenn man nur die Köpfe sieht? - interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Eine erfundene Filiale mit c gleichen Kassen, je Kasse eine Schlange. Die Kundschaft sieht beim Anstellen nur die Köpfe (oder die Artikel der Warenkörbe);
gemessen wird, was die fehlende Information kostet, ob Wechseln sie ersetzt und was eine Express-Kasse bewirkt. Anwendungsbeispiel, keine Beratung.

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import slw_constants as C
import slw_evaluation as ev
import slw_exact as X
import slw_model as M
import slw_study as ST
import slw_visualization as V
from slw_layout import dunkles_design, kopf_css
from slw_texts import ASSUMPTIONS_MARKDOWN, BEGRIFFE_MARKDOWN, RAND_MARKDOWN, SYMBOLE_MARKDOWN
from slw_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Welche Kasse, wenn man nur die Köpfe sieht? – Sebastian Hanisch", layout="wide")

TAB_NAMES = ("1 · Wer sieht was?", "2 · Wechseln", "3 · Express-Spur")
MODE_LABELS = {"strict": "Strikt: Kleine nur an die Express-Kasse", "free": "Frei: Kleine überall, Große nicht an die Express-Kasse",
               "priority": "Vorfahrt für Kleine in einer gemeinsamen Schlange (anderes System)"}


@st.cache_data(show_spinner=False)
def _live_ladder(settings, sigma):
    return ev.live_ladder(settings, sigma)


@st.cache_data(show_spinner=False)
def _live_jockey(settings, qs):
    return ev.live_jockey(settings, qs)


@st.cache_data(show_spinner=False)
def _live_express(settings, mode, k, n_exp):
    return ev.live_express(settings, mode, k, n_exp)


def n_text(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def live_note(runs: int, n: int, seed: int) -> str:
    return (f"Live gerechnet: {runs} gepaarte Läufe zu je {n_text(n)} Kunden, Zufalls-Seed {seed}; Fehlerbalken und ± sind Standardfehler über die Läufe. "
            "Bei wenigen Läufen sind die Spannen grob. Die ersten 10 % der Kunden jedes Laufs zählen nicht (Einschwingzeit).")


def ci(x) -> str:
    """„Mittel ± Standardfehler“ mit deutschem Komma."""
    return f"{ev.de(x[0])} ± {ev.de(x[1])}"


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in slw_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🛒 Welche Kasse, wenn man nur die Köpfe sieht?")
st.markdown(
    """
**Anwendungsbeispiel, keine Beratung: alle Zahlen sind erfundene Modellannahmen, keine Handelsdaten.** Fall-Demo zur Kundschaft einer erfundenen **Filiale** mit
gleichen **Kassen**, je Kasse eine Schlange. Du siehst vier Köpfe und einen Wagen mit 50 Artikeln: **welche Schlange?** Gemessen wird, was es kostet, nur die
Köpfe (oder die Artikel) zu sehen, statt die **Restarbeit** jeder Schlange; ob **Wechseln** die fehlende Information ersetzt; und was eine **Express-Kasse** bewirkt.

Drei Reiter, je ein Experiment mit Verdikt: **1 · Wer sieht was?**, **2 · Wechseln**, **3 · Express-Spur**. Darunter die Expander **🔧 Wie wir das erreichen**,
**⚠️ Annahmen, Grenzen und bekannte Probleme** und **📐 Mathematische Formulierung**. Kleine Filialen (c bis 12) werden live gerechnet, die Größen c = 4, 10, 50 und 200
sind vorgerechnet (Studie mit 10 gepaarten Läufen je Zelle; 50 und 200 Kassen stehen für die Vergleichbarkeit mit `power-of-d-demo`, es sind keine Filialgrößen).
Wer zuerst den Kern ohne Formeln lesen will, öffnet **💬 In einfachen Worten**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/schlangenwahl-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Eine erfundene Filiale hat mehrere gleiche Kassen, jede mit einer eigenen Schlange. Wer sich anstellt, sieht meist nur die Köpfe, nicht die Arbeit in den Einkaufswagen: Eine Schlange mit vielen kleinen Einkäufen kann schneller vorankommen als eine mit einem einzigen vollen Wagen. Die Demo misst in einer Simulation, wie viel Wartezeit es kostet, nur die Köpfe zu sehen statt die Restarbeit jeder Schlange. Sie prüft außerdem, ob die Artikelzahl, das Wechseln der Schlange oder eine Express-Kasse einen Teil davon zurückholen und wann sie es nicht tun. Alle Zahlen sind erfundene Modellannahmen; es ist ein Anwendungsbeispiel, keine Beratung.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/schlangenwahl-erklaert.html)
        """
    )
# erklaerseite:einfach:end
st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Filiale und Kundschaft**")
    model = st.selectbox("Bedienzeit an der Kasse", C.MODELS, format_func=C.MODEL_LABELS.get, key="model_select",
                         help="Exponentiell: Mittel 60 s, die Artikelzahl sagt nichts über die Bedienzeit. Warenkorb: Bedienzeit = 20 s + 3 s je Artikel, Artikelzahl lognormal "
                              "(erfundene Parameter). ln15 hat den schwereren Tail (sehr große Wagen).")
    c = st.slider("Kassen c (live gerechnet)", *bounds("c_slider"), key="c_slider",
                  help="So viele gleiche Kassen hat die erfundene Filiale; jede hat ihre eigene Schlange. Größere Filialen (4, 10, 50, 200 Kassen) sind unten vorgerechnet.")
    rho = st.select_slider("Last je Kasse ρ", options=C.RHOS, format_func=lambda r: f"{round(100 * r)} %", key="rho_select",
                           help="Auslastung je Kasse: Ankunftsrate mal mittlere Bedienzeit, geteilt durch die Zahl der Kassen. Vorgerechnet sind 80, 90 und 95 %.")
    seed = st.number_input("Zufalls-Seed der Live-Läufe", *bounds("seed_input"), key="seed_input", step=1,
                           help="Gleicher Zufalls-Seed, gleiche Ankünfte und Warenkörbe für alle Regeln (gepaarter Vergleich).")
    st.button("🎲 Neue Läufe (anderer Zufalls-Seed)", width="stretch", on_click=randomize_seed)

sync_query_params({"model_select": model, "c_slider": int(c), "rho_select": rho, "seed_input": int(seed)})
settings = ev.Settings(model, int(c), float(rho), int(seed))

reiter = st.segmented_control("Reiter", TAB_NAMES, default=TAB_NAMES[0], key="reiter", label_visibility="collapsed", width="stretch")
reiter = reiter or TAB_NAMES[0]


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Reiter 1: Wer sieht was?
# ---------------------------------------------------------------------------------------------------------------------------------------------
def tab_sicht():
    st.markdown("## 👀 Wer sieht was?")
    st.markdown(
        "Jeder Kunde stellt sich bei der Ankunft an **einer** Schlange an und bleibt dort (kein Wechseln, das ist Reiter 2). Verglichen werden vier Sichten: "
        "**nur Köpfe** (Zahl der Kunden je Schlange), **Artikelzahl** (die Artikel in den Wagen, der Bediente voll gezählt), **Restarbeit mit Schätzfehler** (die "
        "verbleibende Arbeit je Schlange mal einem zufälligen Faktor) und die genaue **Restarbeit**. Wer die genaue Restarbeit sieht, wartet **exakt wie in einer "
        "gemeinsamen Schlange** (gleiche Ankünfte und Wagen, Lauf für Lauf; Begründung unter 📐, Test in `tests/` für c = 1, 2, 3 und 5)."
    )
    sigma = st.select_slider("Schätzfehler σ der Restarbeit (Modellannahme, kein Befund über Menschen)", options=C.SIGMAS, value=1.0, key="sigma_select",
                             format_func=lambda s: str(s).replace(".", ","),
                             help="Die Restarbeit jeder Schlange wird mit exp(σ·Z) multipliziert (Z standardnormal, je Schlange neu). σ = 0,5: etwa Faktor 1,65 je Standardabweichung; σ = 4: Faktor 55.")
    with st.spinner(f"Rechne {C.LIVE_RUNS} Läufe zu je {n_text(C.LIVE_N)} Kunden …"):
        res = _live_ladder(settings, sigma)
    s, ns = res["ladder"], res["noise"]
    pooled = s["pooled"]
    mean_s = M.get_model(settings.model).mean_s
    cv2 = M.get_model(settings.model).cv2
    rand = X.pk_wq(settings.rho, mean_s, cv2)
    cols = st.columns(5)
    cols[0].metric("Zufall (exakt gerechnet)", f"{ev.de(rand)} s", delta=f"{ev.de(rand - pooled[0])} s gegen Restarbeit", delta_color="inverse",
                   help="Zufällige Zuteilung: je Kasse eine M/G/1-Schlange, Pollaczek-Chintschin. Exakt, nicht simuliert.")
    cols[1].metric("Nur Köpfe", f"{ev.de(s['heads'][0])} s", delta=f"{ev.de(s['heads'][0] - pooled[0])} s gegen Restarbeit", delta_color="inverse")
    if s["items"] is not None:
        cols[2].metric("Artikelzahl", f"{ev.de(s['items'][0])} s", delta=f"{ev.de(s['items'][0] - pooled[0])} s gegen Restarbeit", delta_color="inverse")
    else:
        cols[2].metric("Artikelzahl", "= nur Köpfe", delta="ohne Wirkung bei exponentieller Bedienzeit", delta_color="off")
    sig = ns["sigma"][str(sigma)]
    cols[3].metric(f"Restarbeit, Schätzfehler σ = {str(sigma).replace('.', ',')}", f"{ev.de(sig['wait'][0])} s",
                   delta=f"{ev.de(sig['wait'][0] - pooled[0])} s gegen Restarbeit", delta_color="inverse")
    cols[4].metric("Restarbeit = gemeinsame Schlange", f"{ev.de(pooled[0])} s", delta="Referenz", delta_color="off")
    rows = [{"label": "Zufall (exakt)", "mean": rand, "se": 0.0, "color": C.COLORS["random"]},
            {"label": "Nur Köpfe", "mean": s["heads"][0], "se": s["heads"][1], "color": C.COLORS["heads"]}]
    if s["items"] is not None:
        rows.append({"label": "Artikelzahl", "mean": s["items"][0], "se": s["items"][1], "color": C.COLORS["items"]})
    rows += [{"label": f"Schätzfehler σ = {str(sigma).replace('.', ',')}", "mean": sig["wait"][0], "se": sig["wait"][1], "color": C.COLORS["sigma"]},
             {"label": "Restarbeit = gemeinsame Schlange", "mean": pooled[0], "se": pooled[1], "color": C.COLORS["workload"]}]
    st.plotly_chart(V.build_waits(rows), width="stretch", key="chart_sicht")
    st.caption(live_note(s["runs"], s["n"], settings.seed))

    st.markdown("### ❓ Kernfrage: Was kostet es, nur die Köpfe zu sehen?")
    for verdict in (ev.verdict_heads(s), ev.verdict_items(s), ev.verdict_noise(ns)):
        getattr(st, verdict[0])(verdict[1])

    st.markdown("---")
    st.markdown("### 📊 Vorgerechnet: die Größen c = 4, 10, 50 und 200")
    st.markdown(
        f"Studie mit **{ST.RUNS} gepaarten Läufen** je Zelle (200.000 Kunden bei c ≤ 10, 300.000 bei c = 50 und 200; Zufalls-Seeds {ST.MEASURE_SEED0} bis "
        f"{ST.MEASURE_SEED0 + ST.RUNS - 1}), Bedienzeit „{C.MODEL_LABELS[settings.model]}“. Das Verhältnis wächst mit der Kassenzahl, der **absolute** Abstand sinkt für c ≥ 10 (zwischen c = 4 und 10 kann er bei hoher Last noch leicht steigen)."
    )
    table = []
    for c_ in C.LINIE_C:
        for r_ in C.RHOS:
            cell = ev.study_cell("ladder", settings.model, c_, r_)
            if cell is None:
                continue
            ss = ev.ladder_summary(cell)
            row = {"Kassen c": c_, "Last ρ": f"{round(100 * r_)} %", "Nur Köpfe (s)": ci(ss["heads"]), "Restarbeit = gemeinsam (s)": ci(ss["pooled"]),
                   "Köpfe ÷ gemeinsam": (f"{ev.de(ss['ratio'][0], 2)} ± {ev.de(ss['ratio'][1], 2)}" if ss["ratio_stable"] else f"{ev.de(ss['ratio'][0], 2)} (nicht stabil messbar)"),
                   "Rückblick: bessere Schlange (Köpfe)": ev.pct(ss["regret"][0])}
            if ss["items"] is not None:
                row["Artikelzahl (s)"] = ci(ss["items"])
                row["Artikelzahl gegen Köpfe"] = {"besser": "besser", "schlechter": "schlechter", "gleich": "nicht zu unterscheiden"}[ss["items_verdict"]]
                row["Anteil der Lücke, den die Artikelzahl schließt"] = ev.pct(ss["items_closed"]) if ss["items_closed"] is not None else "–"
            table.append(row)
    if table:
        st.dataframe(table, hide_index=True, width="stretch")
        st.plotly_chart(V.build_ratio_lines(ev.linie_rows(settings.model)), width="stretch", key="chart_ratio")
        st.caption("Linien nur für Zellen, in denen das Verhältnis stabil messbar ist (Standardfehler höchstens 10 % des Verhältnisses). "
                   "„Rückblick“: Anteil der Kundschaft, deren Wartezeit größer war als in der besten anderen Schlange zum Ankunftszeitpunkt (bei bekannten Bedienzeiten der Wartenden).")
    else:
        st.info("Für diese Bedienzeit liegt keine vorgerechnete Zelle vor.")

    with st.expander("📏 Nachrechnung der Verhältnisse von `power-of-d-demo` (exponentielle Bedienzeit)"):
        st.markdown(
            "`power-of-d-demo` misst die Wahl nach Köpfen gegen die gemeinsame Schlange bei exponentieller Bedienzeit. Hier dieselbe Größe, **neu gerechnet** "
            f"({ST.RUNS} Läufe je Zelle, eigener Generator). Die README dort nennt für ρ = 90 % die Verhältnisse 1,34 (c = 10), 2,36 (c = 50) und 4,38 (c = 200) als Mittel aus "
            "vier Läufen, ohne Standardfehler je Zelle; verglichen wird deshalb nur die Größenordnung, ein Urteil „weicht ab“ oder „stimmt“ gibt es ohne diese Spannen nicht."
        )
        lin = []
        for r in ev.linie_rows("exp"):
            if r["c"] == 4:
                continue
            ref = ev.REF_POWER_OF_D["ratio_rho09"].get(r["c"]) if r["rho"] == 0.9 else None
            lin.append({"Kassen c": r["c"], "Last ρ": f"{round(100 * r['rho'])} %",
                        "Köpfe ÷ gemeinsam (diese Demo)": f"{ev.de(r['ratio'][0], 2)} ± {ev.de(r['ratio'][1], 2)}" + ("" if r["ratio_stable"] else " (nicht stabil messbar)"),
                        "README power-of-d-demo": ev.de(ref, 2) if ref else "–"})
        st.dataframe(lin, hide_index=True, width="stretch")

    st.markdown("### 🎛️ Wie genau muss die Sicht sein? (Schätzfehler, vorgerechnet)")
    st.markdown("Restarbeit mal exp(σ·Z) bei Last 90 %: ab welchem σ ist die Information schlechter als gar keine (nur Köpfe)?")
    noise_cells = [(m_, c_) for m_, c_ in ST.NOISE_CELLS]
    labels = [f"{C.MODEL_LABELS[m_].split(' (')[0]}, c = {c_}" for m_, c_ in noise_cells]
    default_idx = next((i for i, (m_, c_) in enumerate(noise_cells) if m_ == settings.model and c_ == 4), 0)
    pick = st.selectbox("Zelle der Studie", range(len(noise_cells)), index=default_idx, format_func=lambda i: labels[i], key="noise_cell")
    nm, nc = noise_cells[pick]
    ncell = ev.study_cell("noise", nm, nc, ST.NOISE_RHO)
    if ncell:
        nsum = ev.noise_summary(ncell)
        st.plotly_chart(V.build_sigma_curve(nsum), width="stretch", key="chart_sigma")
        getattr(st, ev.verdict_noise(nsum)[0])(ev.verdict_noise(nsum)[1])
        st.caption(f"Vorgerechnet: {nsum['runs']} gepaarte Läufe zu je {n_text(nsum['n'])} Kunden, Last 90 %, Zufalls-Seeds {ST.MEASURE_SEED0} bis {ST.MEASURE_SEED0 + ST.RUNS - 1}; "
                   "σ ist eine Modellannahme über die Genauigkeit der Sicht, keine Messung an Menschen.")

    with st.expander("🧮 Handbeispiel: fünf Kunden, zwei Kassen (von Hand nachrechenbar)"):
        hb = ev.handbeispiel(1)
        st.markdown("Bedienzeit 20 s + 3 s je Artikel. Gleichstände: die kleinere Kassennummer. Kunde 3 steht bei **Gleichstand** der Köpfe hinter dem Großeinkauf von Kunde 1.")
        rows_hb = []
        for i, (t, k) in enumerate(zip(hb["arr"], hb["items"])):
            row = {"Kunde": i + 1, "Ankunft (s)": t, "Artikel": k, "Bedienzeit (s)": int(hb["svc"][i])}
            for name in ("Nur Köpfe", "Artikelzahl", "Restarbeit (= gemeinsame Schlange)", "Wechseln"):
                row[f"Wartezeit: {name} (s)"] = int(round(hb[name][i]))
            rows_hb.append(row)
        total = {"Kunde": "Summe", "Ankunft (s)": "", "Artikel": "", "Bedienzeit (s)": ""}
        for name in ("Nur Köpfe", "Artikelzahl", "Restarbeit (= gemeinsame Schlange)", "Wechseln"):
            total[f"Wartezeit: {name} (s)"] = int(round(sum(hb[name])))
        st.dataframe(rows_hb + [total], hide_index=True, width="stretch")
        st.markdown("Beim **Wechseln** (alle aufmerksam) wechselt Kunde 3 bei t = 36 s, weil die Kasse 2 leer ist; dafür trifft es Kunde 4: Die Gleichheit mit der gemeinsamen Schlange gilt **im Mittel**, nicht je Kunde.")
        hb2 = ev.handbeispiel(2)
        st.markdown(f"**Die Artikelzahl kann täuschen:** Kunde 1 hat 30 Artikel, ist aber fast fertig (noch 10 s); Kunde 2 hat 12 Artikel (noch 16 s). Für Kunde 3 (ein Artikel, t = 100 s): "
                    f"Köpfe {int(hb2['Nur Köpfe'][2])} s, Artikelzahl {int(hb2['Artikelzahl'][2])} s, Restarbeit {int(hb2['Restarbeit (= gemeinsame Schlange)'][2])} s.")

    kipp = ev.tipping_rows(settings.rho)
    kind, text = ev.verdict_tipping(kipp, settings.rho)
    getattr(st, kind)(text)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Reiter 2: Wechseln
# ---------------------------------------------------------------------------------------------------------------------------------------------
def tab_wechseln():
    st.markdown("## 🔀 Wechseln")
    st.markdown(
        "Regel: Wahl nach Köpfen bei der Ankunft. Danach wechselt, **sobald die längste Schlange mindestens zwei Kunden mehr hat als die kürzeste**, der letzte "
        "wartende aufmerksame Kunde der längsten Schlange ans Ende der kürzesten (er verliert seinen Platz; der Bediente wechselt nie). Der Anteil **q** der "
        "Kundschaft ist aufmerksam, der Rest bleibt, wo er steht. Mit q = 0 ist es „nur Köpfe“."
    )
    q = st.select_slider("Anteil aufmerksamer Kundschaft q", options=C.Q_STEPS, value=1.0, key="q_select", format_func=lambda x: f"{round(100 * x)} %",
                         help="Nur diese Kundschaft schaut nach der Ankunft weiter auf die Schlangen und wechselt gegebenenfalls.")
    qs = tuple(x for x in C.Q_STEPS if x > 0)
    with st.spinner(f"Rechne {C.LIVE_RUNS} Läufe zu je {n_text(C.LIVE_N)} Kunden …"):
        s = _live_jockey(settings, qs)
    pooled, heads = s["pooled"], s["heads"]
    j = s["jockey"].get(str(q))
    cols = st.columns(5)
    cols[0].metric("Nur Köpfe", f"{ev.de(heads[0])} s", delta=f"{ev.de(heads[0] - pooled[0])} s gegen gemeinsame Schlange", delta_color="inverse")
    if j:
        cols[1].metric(f"Wechseln, q = {round(100 * q)} %", f"{ev.de(j['wait'][0])} s", delta=f"{ev.de(j['wait'][0] - pooled[0])} s gegen gemeinsame Schlange", delta_color="inverse")
        cols[3].metric("95-%-Quantil gegen gemeinsame Schlange", f"{ev.de(100 * j['p95_vs_pooled'], 1)} %", delta="Quantil der Wartezeit, Wechseln gegen gemeinsam", delta_color="off")
        cols[4].metric("Wechsel je Kunde", ev.de(j["moves"], 2), delta="Anzahl Wechsel ÷ Anzahl Kunden", delta_color="off")
    else:
        cols[1].metric("Wechseln, q = 0 %", f"{ev.de(heads[0])} s", delta="= nur Köpfe", delta_color="off")
        cols[3].metric("95-%-Quantil gegen gemeinsame Schlange", f"{ev.de(100 * (s['p95_heads'] / s['p95_pooled'] - 1), 1)} %", delta="nur Köpfe gegen gemeinsam", delta_color="off")
        cols[4].metric("Wechsel je Kunde", "0", delta="niemand wechselt", delta_color="off")
    cols[2].metric("Gemeinsame Schlange", f"{ev.de(pooled[0])} s", delta="Referenz", delta_color="off")
    points = [{"q": 0.0, "mean": heads[0], "se": heads[1]}] + [{"q": float(k), "mean": v["wait"][0], "se": v["wait"][1]} for k, v in s["jockey"].items()]
    st.plotly_chart(V.build_q_curve(points, heads, pooled), width="stretch", key="chart_q")
    st.caption(live_note(s["runs"], s["n"], settings.seed))

    st.markdown("### ❓ Kernfrage: Reicht Wechseln?")
    kind, text = ev.verdict_jockey(s, q) if j else ("info", "Anteil 0: niemand wechselt, das ist „nur Köpfe“.")
    getattr(st, kind)(text)
    st.info("**Mittel gleich, Reihenfolge nicht:** Wenn alle aufmerksam sind (q = 100 %), stellt das Wechseln die mittlere Wartezeit der gemeinsamen Schlange her, aber nicht ihre Reihenfolge (FIFO): wer wechselt, "
            "verliert seinen Platz, und das 95-%-Quantil der Wartezeit kann höher liegen als in der gemeinsamen Schlange (Zahl oben, Tabelle unten).")

    st.markdown("---")
    st.markdown("### 📊 Vorgerechnet: Wechseln bei c = 4, 10 und 50")
    st.markdown(f"Bedienzeit „{C.MODEL_LABELS[settings.model]}“, {ST.RUNS} gepaarte Läufe je Zelle. Bei c = 200 nicht gemessen (Rechenzeit). Wartezeit in Sekunden, Mittel ± Standardfehler.")
    table = []
    for c_ in C.LINIE_C:
        for r_ in C.RHOS:
            cell = ev.study_cell("ladder", settings.model, c_, r_)
            if cell is None or "jockey" not in cell:
                continue
            ss = ev.ladder_summary(cell)
            row = {"Kassen c": c_, "Last ρ": f"{round(100 * r_)} %", "Nur Köpfe": ci(ss["heads"])}
            for qk in ("0.25", "0.5", "0.75", "1.0"):
                row[f"q = {round(100 * float(qk))} %"] = ci(ss["jockey"][qk]["wait"])
            j1 = ss["jockey"]["1.0"]
            row["Gemeinsame Schlange"] = ci(ss["pooled"])
            row["q = 100 % gegen gemeinsam"] = {"gleich": "nicht zu unterscheiden", "besser": "besser", "schlechter": "schlechter"}[j1["vs_pooled_verdict"]]
            row["Wechsel je Kunde (q = 100 %)"] = ev.de(j1["moves"], 2)
            row["95-%-Quantil gegen gemeinsam (q = 100 %)"] = f"{ev.de(100 * j1['p95_vs_pooled'], 1)} %"
            table.append(row)
    if table:
        st.dataframe(table, hide_index=True, width="stretch")
    st.caption("„Nicht zu unterscheiden“: Differenz der gepaarten Läufe höchstens 3 Standardfehler (eine Festlegung der Demo). Bei 50 Kassen schließt q = 50 % nur 7 bis 19 % und q = 75 % 18 bis 36 % der "
               "Lücke (über die 9 Zellen; Spalten q = 25 bis 75 % gegen Köpfe und gemeinsame Schlange lesen); bei 200 Kassen nicht gemessen.")


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Reiter 3: Express-Spur
# ---------------------------------------------------------------------------------------------------------------------------------------------
def tab_express():
    st.markdown("## ⚡ Express-Spur")
    st.markdown(
        "Eine oder mehrere Kassen sind **Express-Kassen**; Warenkörbe bis zur Grenze k Artikel („Kleine“) dürfen dorthin. **Strikt:** Kleine **nur** an die Express-Kassen. "
        "**Frei:** Kleine überall, Große nur an die übrigen Kassen. Innerhalb der erlaubten Kassen wählt jeder nach Köpfen. **Vorfahrt** ist ein anderes System "
        "(`priority-queue-demo`): eine gemeinsame Schlange, in der wartende Kleine vor Großen bedient werden; sie braucht das Wissen über die Wagengröße schon beim Anstellen "
        "und steht hier nur als stärkerer Gegner."
    )
    if settings.model == "exp":
        st.info("Bei exponentieller Bedienzeit gibt es keine Warenkörbe, die man trennen könnte. Wähle links ein Warenkorb-Modell (ln10 oder ln15).")
        return
    mode = st.radio("Art der Express-Kasse", list(MODE_LABELS), format_func=MODE_LABELS.get, key="express_mode", horizontal=False)
    k = st.slider("Grenze k (Artikel)", C.EXPRESS_K_MIN, C.EXPRESS_K_MAX, C.DEFAULT_EXPRESS_K, key="express_k",
                  help="Warenkörbe bis zu dieser Artikelzahl gelten als klein.")
    n_max = min(C.EXPRESS_N_MAX, settings.c - 1)
    if n_max >= 2:
        n_exp = st.slider("Zahl der Express-Kassen", 1, n_max, 1, key="express_n", disabled=(mode == "priority"),
                          help="Bei Vorfahrt ohne Wirkung (es gibt keine eigenen Kassen).")
    else:
        n_exp = 1
        st.caption("Bei zwei Kassen gibt es genau eine Express-Kasse.")
    with st.spinner(f"Rechne {C.LIVE_RUNS} Läufe zu je {n_text(C.LIVE_N)} Kunden …"):
        e = _live_express(settings, mode, int(k), int(n_exp))
    if mode != "priority":
        ex, nl = e["load_express"], e["load_normal"]
        lc = st.columns(2)
        lc[0].metric("Last je Express-Kasse (exakt)" if ex is not None else "Last je Express-Kasse", ev.de(ex, 2) if ex is not None else "nicht in einer Formel",
                     help="Strikt: λ·E[S; Korb ≤ k]/Zahl der Express-Kassen. Frei: hängt an der Wahl nach Köpfen und ist nicht in einer Formel zu fassen.")
        lc[1].metric("Last je normale Kasse (strikt: exakt, frei: Untergrenze)" if mode == "free" else "Last je normale Kasse (exakt)", ev.de(nl, 2),
                     help="λ·E[S; Korb > k]/Zahl der normalen Kassen: die Last, die allein von den Großen kommt. Ab 1 wächst die Schlange mit der Lauflänge.")
    cols = st.columns(3)
    cols[0].metric("Wartezeit, alle", f"{ev.de(e['wait'][0])} s", delta=f"{ev.de(e['vs_heads'][0])} s gegen nur Köpfe ohne Express", delta_color="inverse")
    if "small" in e:
        cols[1].metric(f"Kleine (bis {k} Artikel)", f"{ev.de(e['small'][0])} s", delta=f"{ev.de(e['small'][0] - e['heads_small'][0])} s gegen nur Köpfe", delta_color="inverse")
    if "large" in e:
        cols[2].metric(f"Große (mehr als {k} Artikel)", f"{ev.de(e['large'][0])} s", delta=f"{ev.de(e['large'][0] - e['heads_large'][0])} s gegen nur Köpfe", delta_color="inverse")
    bars = [{"label": "Nur Köpfe, ohne Express", "all": e["heads"], "small": e.get("heads_small"), "large": e.get("heads_large")},
            {"label": {"strict": "Strikte Express-Kasse", "free": "Freie Express-Kasse", "priority": "Vorfahrt"}[mode], "all": e["wait"], "small": e.get("small"), "large": e.get("large")}]
    st.plotly_chart(V.build_express(bars), width="stretch", key="chart_express")
    st.caption(live_note(e["runs"], C.LIVE_N, settings.seed))

    st.markdown("### ❓ Kernfrage: Hilft eine Express-Kasse?")
    kind, text = ev.verdict_express(e)
    getattr(st, kind)(text)

    st.markdown("---")
    st.markdown("### 📊 Vorgerechnet: Standard und abgestimmt")
    st.markdown(
        f"{ST.RUNS} gepaarte Läufe zu je {n_text(ST.EXPRESS_N)} Kunden, Zufalls-Seeds {ST.MEASURE_SEED0} bis {ST.MEASURE_SEED0 + ST.RUNS - 1}. **Standard:** Grenze {ST.EXPRESS_STD_K}, eine Express-Kasse. "
        f"**Abgestimmt:** Grenze k ∈ {{{', '.join(map(str, ST.EXPRESS_K_GRID))}}} und Zahl der Express-Kassen auf **getrennten** Zufalls-Seeds ({', '.join(map(str, ST.TUNE_SEEDS))}, je {n_text(ST.EXPRESS_TUNE_N)} Kunden) "
        "gewählt, nur unter Einstellungen, deren Lasten unter 0,97 liegen; gemessen auf den Seeds der Messung. So steht der Express-Kasse eine ebenso abgestimmte Gegenseite gegenüber. "
        f"Bei der **Vorfahrt** (eine gemeinsame Schlange, keine eigenen Express-Kassen) heißt Standard: Grenze {ST.EXPRESS_STD_K}; abgestimmt: die Grenze k aus demselben Raster, auf denselben getrennten "
        "Zufalls-Seeds gewählt. Der Vergleich ist immer mit „nur Köpfe“ ohne Express; die Wartezeit der gemeinsamen Schlange ohne Vorfahrt steht zum Vergleich über der Tabelle."
    )
    keys = [(m_, c_, r_) for m_, c_ in ST.EXPRESS_CELLS for r_ in ST.EXPRESS_RHOS]
    labels = [f"{C.MODEL_LABELS[m_].split(' (')[0]}, c = {c_}, Last {round(100 * r_)} %" for m_, c_, r_ in keys]
    cur = (settings.model, settings.c, settings.rho)
    default_idx = keys.index(cur) if cur in keys else next((i for i, kk in enumerate(keys) if kk[0] == settings.model), 0)
    pick = st.selectbox("Zelle der Studie", range(len(keys)), index=default_idx, format_func=lambda i: labels[i], key="express_cell")
    cell = ev.study_cell("express", *keys[pick])
    if cell:
        table = []
        for name, label in (("std_strict", "Strikt, Standard"), ("tuned_strict", "Strikt, abgestimmt"), ("std_free", "Frei, Standard"), ("tuned_free", "Frei, abgestimmt"),
                            ("std_priority", "Vorfahrt, Standard"), ("tuned_priority", "Vorfahrt, abgestimmt")):
            entry = cell.get(name)
            if not entry:
                table.append({"Konfiguration": label, "k": "–", "Express-Kassen": "–", "Last Express / normal": "–", "Wartezeit (s)": "keine stabile Einstellung im Raster",
                              "Differenz zu Köpfe (s)": "–", "Gegen Köpfe": "–", "Kleine (s)": "–", "Große (s)": "–"})
                continue
            es = ev.express_summary(entry)
            if es["load_normal"] is None:
                load = "–"
            else:
                load = f"{ev.de(es['load_express'], 2) if es['load_express'] is not None else 'n. f.'} / {ev.de(es['load_normal'], 2)}"
            row = {"Konfiguration": label, "k": es["k"], "Express-Kassen": es["n_exp"] if es["mode"] != "priority" else "–", "Last Express / normal": load}
            if not es["stable"]:
                row.update({"Wartezeit (s)": "überlastet", "Differenz zu Köpfe (s)": "–", "Gegen Köpfe": "überlastet", "Kleine (s)": "–", "Große (s)": "–"})
            else:
                row.update({"Wartezeit (s)": ci(es["wait"]), "Differenz zu Köpfe (s)": ci(es["vs_heads"]),
                            "Gegen Köpfe": {"besser": "besser", "schlechter": "schlechter", "gleich": "nicht zu unterscheiden"}[es["verdict"]],
                            "Kleine (s)": ci(es["small"]) if "small" in es else "–", "Große (s)": ci(es["large"]) if "large" in es else "–"})
            table.append(row)
        base = ev.ms([b["wait"] for b in cell["baseline"]["heads"]])
        st.markdown(f"Nur Köpfe ohne Express: **{ev.de(base[0])} ± {ev.de(base[1])} s**; gemeinsame Schlange: "
                    f"**{ci(ev.ms([b['wait'] for b in cell['baseline']['pooled']]))} s**.")
        st.dataframe(table, hide_index=True, width="stretch")
        st.caption("„n. f.“: bei freier Express-Kasse nicht in einer Formel zu fassen. „Überlastet“: eine Spur mit Last von mindestens 0,97 (exakt gerechnet); die Wartezeit wächst dann mit der Lauflänge "
                   "und wird nicht als Ergebnis gelesen. Express wurde bei c = 50, c = 200 und Last 95 % nicht gemessen.")


with st.container():
    if reiter == TAB_NAMES[0]:
        tab_sicht()
    elif reiter == TAB_NAMES[1]:
        tab_wechseln()
    else:
        tab_express()

st.markdown("---")

# ---------------------------------------------------------------------------------------------------------------------------------------------
# Expander
# ---------------------------------------------------------------------------------------------------------------------------------------------
with st.expander("🔧 Wie wir das erreichen – vollständiger Methodenvergleich"):
    tab_rules, tab_exact, tab_tests = st.tabs(["Die Regeln", "🧮 Exakte Referenz", "Gegenproben"])
    with tab_rules:
        st.markdown(
            "| Regel | Was die Kundschaft sieht | Verfahren |\n|---|---|---|\n"
            "| **Zufall** | nichts | Kasse ⌊u·c⌋; nur als exakte Referenz (Pollaczek-Chintschin), nicht simuliert |\n"
            "| **Nur Köpfe** | Kunden je Schlange (Bediener mitgezählt) | kleinste Zahl; Gleichstand: r-te von mehreren, r = ⌊u·Anzahl⌋ |\n"
            "| **Artikelzahl** | Artikel aller Wagen je Schlange (Bediener voll gezählt) | kleinste Summe; Gleichstand wie oben |\n"
            "| **Restarbeit mit Schätzfehler** | Restarbeit mal exp(σ·Z) | kleinster Schätzwert; eine freie Kasse erkennt der Kunde immer |\n"
            "| **Restarbeit** (σ = 0) | verbleibende Bedienzeit je Schlange | kleinste Restarbeit **=** gemeinsame Schlange, Lauf für Lauf (geprüft für c = 1, 2, 3 und 5) |\n"
            "| **Wechseln** | Köpfe, danach laufend | längste minus kürzeste ≥ 2: letzter wartender aufmerksamer Kunde der längsten ans Ende der kürzesten |\n"
            "| **Express** | Artikelzahl des eigenen Wagens | strikt oder frei, Wahl nach Köpfen unter den erlaubten Kassen |\n"
            "| **Vorfahrt** (Prioritätsregel) | Artikelzahl des eigenen Wagens | gemeinsame Schlange, wartende Kleine vor Großen, nicht unterbrechend |\n\n"
            "Alle Schlangen sind FIFO. **Zähleinheit** ist die Wartezeit: Ankunft bis Bedienbeginn in Sekunden (die Bedienzeit zählt nicht). Die Ankünfte sind Poisson; die Last je Kasse ρ "
            "ist Ankunftsrate mal mittlere Bedienzeit durch c. Gepaarter Vergleich: alle Regeln eines Laufs sehen dieselben Ankünfte und Wagen. Zufall kommt aus SplitMix64 mit einem "
            "eigenen Logarithmus (kein Bibliothekslogarithmus), damit gleiche Zufalls-Seeds dieselben Folgen liefern."
        )
        st.markdown("**Was die Auswahl „Bedienzeit an der Kasse“ bedeutet** (Mittel und Variationskoeffizient² sind aus der Verteilung gerechnet, nicht simuliert):")
        model_rows = []
        for name_ in C.MODELS:
            mm_ = M.get_model(name_)
            model_rows.append({
                "Bedienzeit": C.MODEL_LABELS[name_],
                "Mittel (s)": ev.de(mm_.mean_s), "Variationskoeffizient²": ev.de(mm_.cv2, 2),
                "Mittel der Artikelzahl": ev.de(mm_.mean_items) if mm_.mean_items is not None else "– (Platzhalter)",
                "Wirkung der Artikelzahl": "Artikelregel = nur Köpfe (Festlegung)" if not mm_.has_items else "Artikelzahl bestimmt die Bedienzeit",
            })
        st.dataframe(model_rows, hide_index=True, width="stretch")
        st.markdown("**Was die Art der Express-Kasse bedeutet** (Reiter 3):")
        st.dataframe([
            {"Art": MODE_LABELS["strict"], "Kleine (bis k Artikel)": "nur an die Express-Kassen", "Große": "nur an die übrigen Kassen",
             "Vorteil": "kurze Wege für kleine Wagen", "Nachteil": "die Express-Kasse kann überlastet sein (Last ab 1 je Kasse)"},
            {"Art": MODE_LABELS["free"], "Kleine (bis k Artikel)": "an jede Kasse", "Große": "nur an die übrigen Kassen",
             "Vorteil": "die Express-Kasse wird nicht allein von den Kleinen belastet", "Nachteil": "Last der Express-Kasse nicht in einer Formel"},
            {"Art": MODE_LABELS["priority"], "Kleine (bis k Artikel)": "eine gemeinsame Schlange, wartende Kleine zuerst", "Große": "warten hinter den Kleinen",
             "Vorteil": "stärkster Gegner im Vergleich", "Nachteil": "ein anderes System: die Wagengröße muss schon beim Anstellen bekannt sein"},
        ], hide_index=True, width="stretch")
        st.markdown(BEGRIFFE_MARKDOWN)

    with tab_exact:
        mm = M.get_model(settings.model)
        lam = X.lambda_of(settings.rho, settings.c, mm.mean_s)
        st.markdown(f"Exakt gerechnet, **nicht simuliert**, für die gewählte Filiale (c = {settings.c}, ρ = {round(100 * settings.rho)} %, E[S] = {ev.de(mm.mean_s)} s, cv² = {ev.de(mm.cv2, 2)}):")
        st.metric("Zufallszuteilung (je Kasse eine M/G/1-Schlange, Pollaczek-Chintschin)", f"{ev.de(X.pk_wq(settings.rho, mm.mean_s, mm.cv2))} s")
        if settings.model == "exp":
            st.metric("Gemeinsame Schlange (Erlang C, M/M/c)", f"{ev.de(X.erlang_c_wq(settings.c, lam, mm.mean_s))} s")
            st.caption("Bei exponentieller Bedienzeit ist die gemeinsame Schlange exakt Erlang C; die Live-Rechnung im Reiter 1 muss im Rahmen ihrer Standardfehler darauf liegen (Test).")
        else:
            st.caption("Für die Warenkorb-Bedienzeit gibt es keine geschlossene Formel der gemeinsamen Schlange (M/G/c); sie wird simuliert (jeder Kunde geht zu der Kasse, die zuerst frei wird). "
                       "Die Näherung von Lee und Longton wird hier bewusst nicht benutzt.")
    with tab_tests:
        st.markdown(
            "- **Handbeispiele von Hand gerechnet** (fünf Kunden, zwei Kassen; Erlang C für c = 2 über zwei Rechenwege; Last der strikten Express-Kasse) sind Tests.\n"
            "- **Orakel:** Erlang C gegen die Geburts-Sterbe-Kette; Zufallszuteilung gegen M/M/1; Wahl nach Köpfen bei c = 2 und 3 gegen die abgeschnittene Markov-Kette (gelöst, "
            "nicht simuliert); Restarbeit-Wahl gegen eine zweite Umsetzung mit expliziten Schlangen und gegen die gemeinsame Schlange (Lauf für Lauf gleich, c = 1, 2, 3 und 5); Wechseln gegen eine zweite "
            "Umsetzung mit Schlangenlisten; Warenkorbverteilung gegen `scipy.stats`; Kipp-Faktor gegen Erlang C.\n"
            "- **Eigenschaftstests:** Wartezeit ≥ 0, in der gemeinsamen Schlange Bedienbeginn in Ankunftsreihenfolge, beim Wechseln nach jedem Ereignis Längenunterschied höchstens 1 (alle aufmerksam) und nie eine freie Kasse bei Wartenden, "
            "eine Kasse: alle Regeln gleich, q = 0 ist „nur Köpfe“, σ = 0 ist die gemeinsame Schlange.\n"
            "- **Studie:** jede Zahl der README steht in `slw_study.json` (Erzeuger `slw_study.py`, Nachrechnung mit `--check`)."
        )

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(ASSUMPTIONS_MARKDOWN)

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/schlangenwahl-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind $c$ gleiche Kassen mit je einer Schlange, zufällige Ankünfte mit der Rate $\lambda$ und die Bedienzeit $S$. Gesucht ist die mittlere Wartezeit (Ankunft bis Bedienbeginn) je Regel der Schlangenwahl.

| Symbol | Bedeutung |
|---|---|
| $c$ | Zahl der Kassen |
| $\lambda$ | Ankunftsrate je Sekunde |
| $S$, $E[S]$, $cv^2$ | Bedienzeit, ihr Mittel, ihr quadrierter Variationskoeffizient |
| $\rho = \lambda E[S]/c$ | Last je Kasse; $a = \lambda E[S] = \rho c$ |
| $K$ | Artikelzahl eines Wagens (ganzzahlig, 1 bis 200) |
| $D_j(t)$ | Zeitpunkt, zu dem Schlange $j$ nach den bisher Zugewiesenen leer ist |
| $R_j(t) = \max(D_j(t) - t, 0)$ | Restarbeit der Schlange $j$ zur Zeit $t$ |
| $\sigma$, $Z_j$ | Schätzfehler der Sicht (Modellannahme), standardnormal je Schlange |
| $n$, $k$ | Zahl der Express-Kassen, Grenze der Artikelzahl für kleine Wagen |
| $f$ | Faktor auf die Bedienzeit (langsamere Bediener) |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/schlangenwahl-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(SYMBOLE_MARKDOWN)
    st.markdown("**Bedienzeit.** Exponentiell mit Mittel 60 s, oder Warenkorb: Artikelzahl K gerundet lognormal mit Median m und Streuung s der Logarithmen, μ = ln m,")
    st.markdown(r"$$S = 20\,\mathrm{s} + 3\,\mathrm{s}\cdot K,\qquad P(K=k)=\Phi\!\left(\tfrac{\ln(k+\frac12)-\mu}{s}\right)-\Phi\!\left(\tfrac{\ln(k-\frac12)-\mu}{s}\right),\quad k=1,\dots,200$$")
    st.markdown(RAND_MARKDOWN)
    st.markdown("**Gemeinsame Schlange und Restarbeit.** Kommt ein Kunde zur Zeit t, hat Schlange j die Restarbeit R_j(t). Wahl der kleinsten Restarbeit und Wartezeit")
    st.markdown(r"$$W(t)=\min_j R_j(t)$$")
    st.markdown("sind pfadweise dieselbe Zuweisung wie in einer gemeinsamen FCFS-Schlange (in beiden bekommt der Kunde die Kasse, die zuerst frei wird); beide Systeme sind arbeitserhaltend.")
    st.markdown("**Exakte Referenzen (exponentielle Bedienzeit).** Gemeinsame Schlange M/M/c (Erlang C) mit a = ρ·c:")
    st.markdown(r"$$C(c,a)=\frac{\frac{a^c}{c!}\cdot\frac{c}{c-a}}{\sum_{k=0}^{c-1}\frac{a^k}{k!}+\frac{a^c}{c!}\cdot\frac{c}{c-a}},\qquad W_q=\frac{C(c,a)\,E[S]}{c-a}$$")
    st.markdown("Zufallszuteilung: je Kasse eine M/G/1-Schlange mit Last ρ (Pollaczek-Chintschin, gilt für jede Bedienzeitverteilung):")
    st.markdown(r"$$W_q^{\mathrm{Zufall}}=\frac{\rho\,E[S]\,(1+cv^2)}{2\,(1-\rho)}$$")
    st.markdown("**Schätzfehler.** Der Kunde wählt die Schlange mit dem kleinsten Schätzwert")
    st.markdown(r"$$\tilde R_j=R_j\cdot e^{\sigma Z_j},\qquad Z_j\sim\mathcal N(0,1)\ \text{unabhängig};\qquad R_j=0\ \text{wird immer erkannt.}$$")
    st.markdown("**Last bei strikter Express-Kasse** (n Express-Kassen, Grenze k, Wagen bis k Artikel nur dorthin):")
    st.markdown(r"$$\rho_{\mathrm{Express}}=\frac{\lambda\,E[S\cdot\mathbf 1_{K\le k}]}{n},\qquad \rho_{\mathrm{normal}}=\frac{\lambda\,E[S\cdot\mathbf 1_{K>k}]}{c-n}$$")
    st.markdown("Ab einer Last von 1 je Spur wächst die Schlange mit der Lauflänge. **Langsamere Bediener:** Der Kipp-Faktor $f^{*}$ ist der Faktor auf E[S], bei dem die gemeinsame Schlange")
    st.markdown(r"$$W_q^{M/M/c}(f^{*}\,E[S])=W_q^{\mathrm{Referenz}}$$")
    st.markdown("genau so lange wartet wie die Referenz mit der ursprünglichen Bedienzeit E[S]. Die Ankunftsrate λ bleibt dabei gleich, die Last der gemeinsamen Schlange steigt also auf $f^{*}$·ρ "
                "und muss unter 1 bleiben (1 ≤ $f^{*}$ < 1/ρ). Referenz ist je nach Vergleich die Zufallszuteilung (exakt gerechnet) oder „nur Köpfe“ (die in der Studie gemessene mittlere Wartezeit, "
                "exponentielle Bedienzeit, gleiche Kassenzahl und Last); gelöst durch Bisektion auf Erlang C. Dasselbe $f^{*}$ lässt sich auf zwei Arten angeben: als Rückgang der Bedienrate, 1 − 1/$f^{*}$, "
                "oder als längere Bedienzeit, $f^{*}$ − 1. Die Demo nennt gegen die Zufallszuteilung den Rückgang der Bedienrate und gegen „nur Köpfe“ die längere Bedienzeit; „an der Gesamtzeit "
                "gemessen“ heißt: Wartezeit plus Bedienzeit $f^{*}$·E[S] der gemeinsamen Schlange gegen Wartezeit plus E[S] bei „nur Köpfe“. "
                "Die Formeln sind das vollständige Rechenmodell der Demo (Poisson-Ankünfte, gleiche Kassen, FIFO, keine Abwanderung); die Wahlregeln selbst sind Algorithmen und stehen oben unter „Die Regeln“.")

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zum Thema: [Handel und Filiale](https://sebastianhanisch.net/handel-filiale-optimierung.html)."
)
