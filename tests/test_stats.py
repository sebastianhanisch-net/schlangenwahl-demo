"""Statistik der gepaarten Läufe (slw_stats): von Hand gerechnete Werte und Eigenschaften."""

import math
import random

import pytest

import slw_stats as T


def test_mittel_standardabweichung_standardfehler_von_hand():
    x = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
    assert T.mean(x) == 5.0
    assert T.sd(x) == pytest.approx(math.sqrt(32.0 / 7.0), rel=1e-12)          # Summe der Abweichungsquadrate 32, durch n − 1
    assert T.se(x) == pytest.approx(math.sqrt(32.0 / 7.0) / math.sqrt(8.0), rel=1e-12)


def test_gepaarte_differenz_von_hand():
    a, b = [10.0, 12.0, 11.0, 11.0], [5.0, 5.5, 4.5, 5.0]
    d, s = T.diff_mean_se(a, b)
    diffs = [5.0, 6.5, 6.5, 6.0]
    assert d == pytest.approx(6.0) and s == pytest.approx(T.sd(diffs) / 2.0)


def test_gepaarte_differenz_ist_enger_als_die_ungepaarte():
    """Gleiche Zufalls-Seeds heben den gemeinsamen Lauf-Einfluss heraus: der Standardfehler der Differenz ist kleiner als der der Einzelmittel."""
    rng = random.Random(3)
    base = [rng.uniform(5, 15) for _ in range(10)]
    a = [v + rng.gauss(0, 0.1) for v in base]
    b = [v * 0.9 + rng.gauss(0, 0.1) for v in base]          # beide hängen stark am gemeinsamen Lauf-Einfluss `base`; die Differenz a − b ≈ 0,1·base + Rauschen
    assert T.diff_mean_se(a, b)[1] < 0.5 * min(T.se(a), T.se(b))


def test_verhaeltnis_der_mittel_von_hand_und_delta_methode_gegen_bootstrap():
    a = [10.0, 12.0, 11.0, 11.0, 9.5, 12.5]
    b = [5.0, 5.5, 4.5, 5.0, 4.8, 5.4]
    ratio, se = T.ratio_mean_se(a, b)
    assert ratio == pytest.approx(T.mean(a) / T.mean(b))
    rng = random.Random(0)
    boots = []
    for _ in range(4000):
        idx = [rng.randrange(len(a)) for _ in a]
        boots.append(T.mean([a[i] for i in idx]) / T.mean([b[i] for i in idx]))
    assert se == pytest.approx(T.sd(boots), rel=0.15)                             # zwei verschiedene Wege zum Standardfehler des Verhältnisses


def test_verhaeltnis_mit_konstantem_nenner_ist_der_standardfehler_des_zaehlers_durch_den_nenner():
    a = [4.0, 6.0, 5.0, 7.0]
    b = [2.0] * 4
    ratio, se = T.ratio_mean_se(a, b)
    assert ratio == 2.75 and se == pytest.approx(T.se(a) / 2.0)


def test_quantil_nearest_rank():
    x = list(range(1, 101))
    assert T.quantile(x, 0.95) == 95 and T.quantile(x, 0.5) == 50 and T.quantile(x, 1.0) == 100 and T.quantile(x, 0.0) == 1
    assert T.quantile([3.0, 1.0, 2.0], 0.5) == 2.0                                 # unsortierte Eingabe


@pytest.mark.parametrize("d,s,erwartet", [(-3.1, 1.0, "besser"), (-3.0, 1.0, "gleich"), (3.0, 1.0, "gleich"), (3.1, 1.0, "schlechter"), (0.0, 0.0, "gleich"),
                                          (1.0, 0.0, "schlechter"), (-1.0, 0.0, "besser")])
def test_urteil_ueber_die_differenz_mit_der_grenze_drei_standardfehler(d, s, erwartet):
    assert T.verdict_of_diff(d, s) == erwartet
