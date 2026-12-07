"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Schwelle und jede Zahl im Text steht hier. Ein Verdikt ist eine reine Funktion (Art, Text)
und bekommt Auswertungen, keine Zufalls-Seeds."""

import slw_evaluation as ev
import slw_study as ST


def make_cell(heads, pooled, items=None, regret=0.3, jockey=None, model="ln10", c=4, rho=0.9):
    runs = len(heads)
    cell = {"model": model, "c": c, "rho": rho, "runs": runs, "n": 1000, "seeds": list(range(1000, 1000 + runs)), "heads": heads, "pooled": pooled,
            "regret_heads": [regret] * runs, "p95_heads": [2.0 * x for x in heads], "p95_pooled": [2.0 * x for x in pooled]}
    if items is not None:
        cell["items"] = items
        cell["regret_items"] = [regret] * runs
    if jockey is not None:
        cell["jockey"] = jockey
    return cell


HEADS = [10.0, 12.0, 11.0, 11.0]                 # Mittel 11,0
POOLED = [5.0, 5.5, 4.5, 5.0]                    # Mittel 5,0; gepaarte Differenz 6,0 ± 0,35


def test_verdict_heads_schlechter_nennt_beide_mittel_differenz_faktor_und_rueckblick():
    s = ev.ladder_summary(make_cell(HEADS, POOLED))
    kind, text = ev.verdict_heads(s)
    assert kind == "info"
    assert "**11,0 s**" in text and "**5,0 s**" in text and "**6,0 ± 0,4 s**" in text and "Faktor 2,20" in text and "30 % der Kundschaft" in text
    assert "grobe Schätzung" not in text


def test_verdict_heads_nicht_stabiles_verhaeltnis_wird_als_grobe_schaetzung_gekennzeichnet():
    # Differenz klar von null (gepaart fast konstant 1,0), aber der Nenner (gemeinsame Schlange, um 0,03 s) schwankt relativ stark: das Verhältnis ist nicht stabil messbar
    s = ev.ladder_summary(make_cell([1.06, 1.01, 1.06, 1.03], [0.05, 0.01, 0.05, 0.02]))
    assert s["gap_verdict"] == "schlechter" and not s["ratio_stable"]
    assert "grobe Schätzung" in ev.verdict_heads(s)[1]


def test_verdict_heads_gleich_bei_differenz_innerhalb_von_drei_standardfehlern():
    s = ev.ladder_summary(make_cell([10.0, 12.0, 11.0, 11.0], [10.1, 11.9, 11.1, 10.9]))
    kind, text = ev.verdict_heads(s)
    assert s["gap_verdict"] == "gleich" and kind == "info" and "nicht von null zu unterscheiden" in text and "3 Standardfehler" in text


def test_verdict_heads_besser_als_die_gemeinsame_schlange_ist_eine_warnung():
    s = ev.ladder_summary(make_cell([4.0, 4.5, 4.0, 4.5], [5.0, 5.5, 5.0, 5.5]))
    kind, text = ev.verdict_heads(s)
    assert kind == "warning" and "widerspricht der Theorie" in text


def test_verdict_items_gegenfall_schlechter_ist_eine_warnung_mit_zahlen():
    s = ev.ladder_summary(make_cell(HEADS, POOLED, items=[12.0, 14.0, 13.0, 13.0]))
    kind, text = ev.verdict_items(s)
    assert s["items_verdict"] == "schlechter" and kind == "warning"
    assert "**Gegenfall:**" in text and "13,0 s" in text and "11,0 s" in text and "2,0 ± 0,0 s" in text


def test_verdict_items_besser_nennt_den_geschlossenen_anteil_der_luecke():
    s = ev.ladder_summary(make_cell(HEADS, POOLED, items=[8.0, 10.0, 9.0, 9.0]))
    kind, text = ev.verdict_items(s)
    assert kind == "success" and "9,0 s" in text and "33 % der Lücke" in text         # (11 − 9)/(11 − 5) = 1/3


def test_verdict_items_gleich():
    s = ev.ladder_summary(make_cell(HEADS, POOLED, items=[10.1, 11.9, 11.1, 10.9]))
    kind, text = ev.verdict_items(s)
    assert kind == "info" and "nicht zu unterscheiden" in text


def test_verdict_items_exponentiell_ist_eine_konstruktion_keine_messung():
    s = ev.ladder_summary(make_cell(HEADS, POOLED, model="exp"))
    kind, text = ev.verdict_items(s)
    assert kind == "info" and "per Konstruktion" in text and "keine Messung" in text


def _noise(sig_values, heads=11.0, pooled=5.0):
    runs = 4
    cell = {"model": "ln10", "c": 4, "rho": 0.9, "runs": runs, "n": 1000, "pooled": [pooled + d for d in (-0.2, 0.2, 0.1, -0.1)],
            "heads": [heads + d for d in (-0.2, 0.2, 0.1, -0.1)], "items": [heads + 1 + d for d in (-0.2, 0.2, 0.1, -0.1)],
            "sigma": {str(s): [v + d for d in (-0.2, 0.2, 0.1, -0.1)] for s, v in sig_values.items()}}
    return ev.noise_summary(cell)


def test_verdict_noise_nennt_das_erste_sigma_ueber_koepfe():
    ns = _noise({0.5: 5.5, 1.0: 8.0, 2.0: 12.0, 4.0: 20.0})
    kind, text = ev.verdict_noise(ns)
    assert kind == "warning" and "Schon bei σ = 2,0" in text and "σ = 0,5: 5,5 s" in text and "σ = 4,0: 20,0 s" in text


def test_verdict_noise_ohne_sigma_ueber_koepfe():
    ns = _noise({0.5: 5.5, 1.0: 8.0})
    kind, text = ev.verdict_noise(ns)
    assert kind == "info" and "Keines der gewählten σ" in text


def _jockey_cell(wait_q1, moves=0.3, p95=(2.0, 2.0, 2.0, 2.0)):
    jockey = {"1.0": {"wait": wait_q1, "p95": [2.0 * x for x in wait_q1], "moves": [moves] * len(wait_q1)}}
    return ev.ladder_summary(make_cell(HEADS, POOLED, jockey=jockey))


def test_verdict_jockey_voll_aufmerksam_gleich_der_gemeinsamen_schlange():
    s = _jockey_cell([5.1, 5.4, 4.6, 5.0])
    kind, text = ev.verdict_jockey(s, 1.0)
    assert kind == "success" and "von der gemeinsamen Schlange (5,0 s) nicht zu unterscheiden" in text and "nur Köpfe“ wartet 11,0 s" in text
    assert "0,30 Wechsel" in text and "95-%-Quantil" in text


def test_verdict_jockey_teilweise_schliesst_einen_teil_der_luecke():
    s = _jockey_cell([8.0, 8.5, 7.5, 8.0])
    kind, text = ev.verdict_jockey(s, 1.0)
    assert kind == "info" and "50 % der Lücke" in text and "8,0 s" in text            # (11 − 8)/(11 − 5)


def test_verdict_jockey_anteil_null_ist_nur_koepfe_und_braucht_keine_jockey_zeile():
    s = ev.ladder_summary(make_cell(HEADS, POOLED))
    kind, text = ev.verdict_jockey(s, 0.0)
    assert kind == "info" and text == "Anteil 0: niemand wechselt, das ist „nur Köpfe“." and not s["jockey"]


def _express_entry(mode, wait, heads_wait, stable=True, small=None, large=None, ex=None, nl=None, k=10):
    runs = []
    for i, (w, h) in enumerate(zip(wait, heads_wait)):
        r = {"wait": w, "small": None if small is None else small[i], "large": None if large is None else large[i], "p95": 2 * w, "share_small": 0.6,
             "heads_wait": h, "heads_small": 40.0, "heads_large": 41.0}
        runs.append(r)
    return {"mode": mode, "k": k, "n_exp": 1, "stable": stable, "load_express": ex, "load_normal": nl, "runs": runs}


def test_verdict_express_ueberlastet_wird_nicht_als_ergebnis_gelesen():
    e = ev.express_summary(_express_entry("strict", [900.0] * 4, [40.0, 41.0, 39.0, 40.0], stable=False, ex=1.15, nl=0.68))
    kind, text = ev.verdict_express(e)
    assert kind == "error" and "Überlastet" in text and "Express-Kasse 1,15" in text and "normale Kasse" not in text and "0,97" in text


def test_verdict_express_besser_schlechter_gleich_und_verschiebung():
    heads = [40.0, 41.0, 39.0, 40.0]
    small, large = [30.0, 31.0, 29.0, 30.0], [70.0, 71.0, 69.0, 70.0]
    worse = ev.express_summary(_express_entry("free", [45.0, 46.0, 44.0, 45.0], heads, small=small, large=large))
    kind, text = ev.verdict_express(worse)
    assert kind == "warning" and "**Schlechter**" in text and "45,0 s" in text and "Kleine (bis 10 Artikel) 30,0 s statt 40,0 s" in text and "Große 70,0 s statt 41,0 s" in text
    better = ev.express_summary(_express_entry("priority", [30.0, 31.0, 29.0, 30.0], heads))
    assert ev.verdict_express(better)[0] == "success" and "Vorfahrt für Kleine in einer gemeinsamen Schlange" in ev.verdict_express(better)[1]
    same = ev.express_summary(_express_entry("free", [40.1, 40.9, 39.1, 39.9], heads))
    kind, text = ev.verdict_express(same)
    assert kind == "info" and "nicht von „nur Köpfe“ zu unterscheiden" in text


def test_verdict_tipping_nennt_beide_spannen_und_das_wort_modellannahme():
    rows = [{"c": 4, "vs_random_rate_drop": 0.06, "vs_heads": 1.01, "ratio_stable": True},
            {"c": 10, "vs_random_rate_drop": 0.08, "vs_heads": 1.03, "ratio_stable": True},
            {"c": 200, "vs_random_rate_drop": 0.099, "vs_heads": 1.9, "ratio_stable": False}]
    kind, text = ev.verdict_tipping(rows, 0.9)
    assert kind == "info" and "Modellannahme" in text and "6,0 %" in text and "9,9 %" in text
    assert "1,0 bis 3,0 % längerer Bedienzeit" in text and "(c = 4, 10)" in text and "power-of-d-demo" in text


def test_source_text_live_und_vorgerechnet():
    s = ev.ladder_summary(make_cell(HEADS, POOLED))
    assert ev.source_text(s, True, 99) == "live gerechnet: 4 gepaarte Läufe zu je 1.000 Kunden, Zufalls-Seed 99"
    assert ev.source_text(s, False) == "vorgerechnet: 4 gepaarte Läufe zu je 1.000 Kunden, Zufalls-Seeds 1000 bis 1003"


def test_stabilitaetsgrenze_der_express_spur_liegt_bei_0_97():
    assert ST.LOAD_LIMIT == 0.97
    assert ST.express_stable("ln10", 0.8, 4, 10, 1, "strict") is False            # Last der Express-Kasse über 1 (exakt, siehe test_handbeispiele)
    assert ST.express_stable("ln10", 0.8, 4, 10, 1, "priority") is True
