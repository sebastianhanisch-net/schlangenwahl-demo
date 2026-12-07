"""Die gefrorene Messdatei slw_study.json: Aufbau, Vollständigkeit, Neu-Rechnen der Kontrollwerte mit dem eigenen Erzeuger und Abgleich mit exakten Werten."""

import math

import pytest

import slw_constants as C
import slw_exact as X
import slw_model as M
import slw_stats as T
import slw_study as ST

DATA = ST.load()


def test_datei_hat_alle_abschnitte_und_meta():
    for part in ("meta", "ladder", "noise", "express", "selfcheck"):
        assert part in DATA, part
    assert DATA["meta"]["runs"] == ST.RUNS == 10 and DATA["meta"]["burn"] == C.BURN_FRACTION
    assert DATA["meta"]["sigmas"] == list(C.SIGMAS) and DATA["meta"]["jockey_q"] == list(ST.JOCKEY_Q)


def _ladder_keys():
    keys = []
    for model in ST.LADDER_MODELS:
        for c in ST.LADDER_C:
            if model == "ln15" and c == 200:
                continue
            keys += [f"{model}|{c}|{rho}" for rho in ST.LADDER_RHO]
    return keys


def test_leiter_hat_jede_zelle_der_linie_ausser_ln15_bei_200_kassen():
    assert sorted(DATA["ladder"]) == sorted(_ladder_keys()) and len(DATA["ladder"]) == 33


@pytest.mark.parametrize("key", _ladder_keys())
def test_leiter_zelle_aufbau_zehn_gepaarte_laeufe_und_ein_seed_je_lauf(key):
    cell = DATA["ladder"][key]
    model, c, rho = key.split("|")
    assert cell["model"] == model and cell["c"] == int(c) and cell["rho"] == float(rho)
    assert cell["runs"] == 10 and cell["seeds"] == [ST.MEASURE_SEED0 + r for r in range(10)] and cell["n"] == ST.ladder_n(int(c))
    for name in ("heads", "pooled", "regret_heads", "p95_heads", "p95_pooled"):
        assert len(cell[name]) == 10 and all(math.isfinite(v) and v >= 0 for v in cell[name]), name
    assert ("items" in cell) == M.get_model(model).has_items
    assert ("jockey" in cell) == (int(c) <= 50)
    if "jockey" in cell:
        assert sorted(cell["jockey"], key=float) == [str(q) for q in ST.JOCKEY_Q]
        for d in cell["jockey"].values():
            assert len(d["wait"]) == len(d["p95"]) == len(d["moves"]) == 10


def test_rauschen_hat_die_fuenf_zellen_mit_allen_sigma():
    assert sorted(DATA["noise"]) == sorted(f"{m}|{c}|{ST.NOISE_RHO}" for m, c in ST.NOISE_CELLS)
    for cell in DATA["noise"].values():
        assert sorted(cell["sigma"], key=float) == [str(s) for s in sorted(C.SIGMAS)] and cell["runs"] == 10
        assert all(len(v) == 10 for v in cell["sigma"].values())


def test_express_hat_die_acht_zellen_und_jede_spur_zehn_laeufe():
    expect = sorted(f"{m}|{c}|{rho}" for m, c in ST.EXPRESS_CELLS for rho in ST.EXPRESS_RHOS)
    assert sorted(DATA["express"]) == expect
    for key, cell in DATA["express"].items():
        assert cell["runs"] == 10 and cell["n"] == ST.EXPRESS_N and len(cell["baseline"]["heads"]) == 10
        for mode in ("strict", "free", "priority"):
            for prefix in ("std", "tuned"):
                entry = cell[f"{prefix}_{mode}"]
                if entry is None:
                    assert prefix == "tuned"          # keine stabile Einstellung im Raster
                    continue
                assert entry["mode"] == mode and len(entry["runs"]) == 10 and entry["k"] in ST.EXPRESS_K_GRID + (ST.EXPRESS_STD_K,), (key, mode, prefix)
                assert 1 <= entry["n_exp"] <= cell["c"] - 1
        assert cell["std_priority"]["stable"] is True


def test_abgestimmte_express_einstellungen_sind_stabil():
    for key, cell in DATA["express"].items():
        for mode in ("strict", "free"):
            entry = cell[f"tuned_{mode}"]
            if entry:
                assert entry["stable"] is True, (key, mode)


def test_kontrollwerte_werden_mit_dem_eigenen_erzeuger_neu_gerechnet_und_stimmen():
    """Die Datei wird mit demselben Erzeuger (slw_study) erzeugt; die kleine Kontrolle rechnet sich in wenigen Sekunden neu. Zahlen sind plattformfest (SplitMix64 und
    eigener Logarithmus ohne Bibliotheks-log), deshalb genügt eine enge Toleranz."""
    saved = DATA["selfcheck"]
    assert saved["n"] == ST.SELFCHECK_N and saved["seed"] == ST.SELFCHECK_SEED
    new = ST.selfcheck_values()
    assert sorted(new) == sorted(saved["cells"])
    for key, vals in new.items():
        old = saved["cells"][key]
        assert vals["moves"] == old["moves"] and vals["items_sum"] == old["items_sum"], key
        for name in ("heads", "pooled", "jockey", "arrival_last"):
            assert vals[name] == pytest.approx(old[name], rel=1e-9), (key, name)


@pytest.mark.parametrize("c", ST.LADDER_C)
def test_exponentielle_gemeinsame_schlange_stimmt_mit_erlang_c_ueberein(c):
    """Orakel an der Datei: Die gemessene Wartezeit der gemeinsamen Schlange bei exponentieller Bedienzeit (M/M/c) liegt beim exakten Erlang-C-Wert."""
    for rho in (0.8, 0.9):
        cell = DATA["ladder"][f"exp|{c}|{rho}"]
        exact = X.erlang_c_wq(c, X.lambda_of(rho, c, 60.0), 60.0)
        m, s = T.mean(cell["pooled"]), T.se(cell["pooled"])
        assert abs(m - exact) <= 4 * s + 0.03 * exact, (c, rho, m, exact, s)


def test_koepfe_sind_nie_besser_als_die_gemeinsame_schlange_ueber_drei_standardfehler():
    """Eine Aussage der Theorie (gleiche Kassen, Arbeitserhaltung der gemeinsamen Schlange): kein Treffer in 33 Zellen, in dem die Köpfe signifikant besser wären."""
    for key, cell in DATA["ladder"].items():
        d, s = T.diff_mean_se(cell["heads"], cell["pooled"])
        assert T.verdict_of_diff(d, s) != "besser", key


def test_jockey_anteil_eins_ist_nie_schlechter_als_koepfe_in_den_zellen_bis_10_kassen():
    for key, cell in DATA["ladder"].items():
        if "jockey" not in cell or cell["c"] > 10:
            continue
        d, s = T.diff_mean_se(cell["jockey"]["1.0"]["wait"], cell["heads"])
        assert T.verdict_of_diff(d, s) != "schlechter", key
