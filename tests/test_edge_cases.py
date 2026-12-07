"""Randfälle, an denen Kernroutinen erfahrungsgemäß brechen (DEMO-PLAYBOOK §12): n = 1, n = 2, Gleichstände, inklusive Grenzen, Extremwerte der Regler."""

import math

import pytest

import slw_constants as C
import slw_evaluation as ev
import slw_exact as X
import slw_model as M
import slw_sim as S
import slw_stats as T
import slw_study as ST


def test_kein_kunde_und_ein_kunde():
    assert S.sim_pooled(3, [], []) == []
    assert S.sim_lanes("heads", 3, [], [], [], [])[0] == []
    assert S.sim_jockey(3, [], [], [], []) == ([], 0)
    assert S.sim_lanes("heads", 3, [5.0], [4], [32.0], [0.5])[0] == [0.0]
    assert S.sim_jockey(3, [5.0], [32.0], [0.5], [True])[0] == [0.0]
    assert S.sim_pooled_priority(2, [5.0], [32.0], [True]) == [0.0]


def test_genau_zwei_kunden():
    """n = 2: der Zweite wartet nur, wenn es nur eine Kasse gibt oder der Erste noch bedient wird und alle Kassen besetzt sind."""
    assert S.sim_pooled(1, [0.0, 10.0], [30.0, 5.0]) == [0.0, 20.0]
    assert S.sim_pooled(2, [0.0, 10.0], [30.0, 5.0]) == [0.0, 0.0]
    w = S.sim_lanes("heads", 2, [0.0, 10.0], [3, 1], [29.0, 23.0], [0.0, 0.0])[0]
    assert w == [0.0, 0.0]


def test_gleichstand_regel_r_te_der_gleich_guten_kassen():
    """u = 0 nimmt die kleinste Kassennummer, u knapp unter 1 die größte unter den gleich guten."""
    L = [1, 0, 0, 2, 0]
    assert S._pick(L, 0, 0.0) == 1
    assert S._pick(L, 0, 0.34) == 2           # ⌊0,34·3⌋ = 1: die zweite der drei leeren Kassen
    assert S._pick(L, 0, 0.999999) == 4
    assert S._pick(L, 1, 0.5) == 0
    arr, items, svc = [0.0, 0.0, 0.0], [1, 1, 1], [23.0] * 3
    w = S.sim_lanes("heads", 3, arr, items, svc, [0.0, 0.0, 0.0])[0]
    assert w == [0.0, 0.0, 0.0]               # drei leere Kassen, drei Kunden zugleich: jeder bekommt eine eigene (Köpfe zählen den Zugewiesenen mit)


def test_gleichzeitige_ankunft_und_abgang_der_abgang_zaehlt_zuerst():
    """Kommt ein Kunde genau, wenn der Bediente fertig wird, ist die Kasse frei (Abgänge mit Zeit ≤ Ankunft werden zuerst verbucht)."""
    arr, items, svc = [0.0, 23.0], [1, 1], [23.0, 23.0]
    assert S.sim_lanes("heads", 1, arr, items, svc, [0.0, 0.0])[0] == [0.0, 0.0]
    assert S.sim_jockey(1, arr, svc, [0.0, 0.0], [True, True])[0] == [0.0, 0.0]
    assert S.sim_pooled(1, arr, svc) == [0.0, 0.0]


def test_express_grenzen_inklusive():
    """Ein Korb mit genau k Artikeln gilt als klein (≤ k); k = 0 macht alle zu Großen, n_exp = c − 1 lässt genau eine normale Kasse."""
    arr, items, svc, u = [0.0, 1.0, 2.0], [10, 11, 10], [50.0, 53.0, 50.0], [0.0] * 3
    # k = 10, strikt, eine Express-Kasse (0): Kunde 1 (10 Artikel) -> Express; Kunde 2 (11) -> normale Kasse 1; Kunde 3 (10) -> Express, wartet bis 50
    w = S.sim_lanes("express", 2, arr, items, svc, u, k=10, n_exp=1, strict=True)[0]
    assert w == [0.0, 0.0, 48.0]


def test_extremwerte_der_regler_rechnen_ohne_fehler():
    for model in C.MODELS:
        for c in (C.C_MIN, C.C_MAX):
            for rho in (C.RHOS[0], C.RHOS[-1]):
                cell = ST.measure_ladder_cell(model, c, rho, runs=2, n=400, seed0=1, jockey_qs=(0.5,))
                s = ev.ladder_summary(cell)
                assert s["heads"][0] >= 0 and s["pooled"][0] >= 0


def test_stabilitaet_und_nenner_null_in_den_saetzen():
    """Hilfsfunktionen mit Nenner null: Verhältnis, Standardfehler bei einem Lauf, leere Aufteilung."""
    assert math.isnan(T.ratio_mean_se([1.0, 2.0], [0.0, 0.0])[0])
    assert math.isnan(T.se([3.0])) and T.verdict_of_diff(1.0, float("nan")) == "gleich"
    assert T.quantile([5.0], 0.95) == 5.0 and T.quantile([1.0, 2.0, 3.0, 4.0], 0.5) == 2.0
    d = ST.split_waits([1.0, 2.0, 3.0, 4.0], [1, 1, 1, 1], 5, 4)
    assert d["large"] is None and d["small"] == pytest.approx(2.5)       # keine Großen: kein Mittel, kein Fehler


def test_kipp_faktor_randfaelle():
    assert X.tipping_factor_vs_wait(4, 0.9, 0.0) == 1.0                        # Ziel null Wartezeit: kein Spielraum
    assert X.tipping_factor_vs_random(1, 0.9) == pytest.approx(1.0, abs=1e-9)  # eine Kasse: gemeinsam = Zufall, kein Spielraum
    assert 1.0 < X.tipping_factor_vs_random(2, 0.5) < 2.0                      # unter 1/ρ
    f = X.tipping_factor_vs_random(200, 0.95)
    assert 1.0 < f < 1.0 / 0.95


def test_express_lasten_randfaelle():
    ex, nl = X.express_loads("ln10", 0.9, 4, 200, 1, True)         # alle Körbe klein: normale Kassen ohne Last
    assert nl == 0.0 and ex == pytest.approx(0.9 * 4 / 1)           # alle Arbeit auf einer Express-Kasse: 4ρ
    ex, nl = X.express_loads("ln10", 0.9, 4, 0, 1, True)            # k = 0: alle Körbe groß
    assert ex == 0.0 and nl == pytest.approx(0.9 * 4 / 3)


def test_zahlenformat_deutsch():
    assert ev.de(1.234, 2) == "1,23" and ev.pct(0.1234, 1) == "12,3 %" and ev.pct(0.0) == "0 %"


def test_modell_unbekannt():
    with pytest.raises(ValueError):
        M.get_model("ln99")
