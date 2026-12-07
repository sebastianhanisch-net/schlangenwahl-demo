"""Orakel-Tests für Zufall und Bedienzeitmodell (anderer Rechenweg): Warenkorbverteilung gegen scipy, Ziehungen gegen die Verteilung, plattformfester Logarithmus gegen die
Dezimalrechnung der Vorlage, Normal- und Exponentialzahlen gegen ihre Momente und Verteilungsfunktion."""

import math
import random
from pathlib import Path

import pytest

import slw_constants as C
import slw_model as M
import slw_random as R
from slw_rng import SplitMix64, exact_log

ROOT = Path(__file__).resolve().parent.parent


def _scipy_pmf(median, sigma, cap=200):
    norm = pytest.importorskip("scipy.stats").norm
    mu = math.log(median)
    p = []
    for k in range(1, cap + 1):
        lo = 0.0 if k == 1 else norm.cdf((math.log(k - 0.5) - mu) / sigma)
        hi = 1.0 if k == cap else norm.cdf((math.log(k + 0.5) - mu) / sigma)
        p.append(hi - lo)
    s = sum(p)
    return [x / s for x in p]


@pytest.mark.parametrize("name", ["ln10", "ln15"])
def test_warenkorbverteilung_gegen_scipy(name):
    median, sigma = C.BASKET_PARAMS[name]
    ks, p = M.basket_pmf(median, sigma)
    ref = _scipy_pmf(median, sigma)
    assert ks == tuple(range(1, 201)) and sum(p) == pytest.approx(1.0, abs=1e-15)
    assert max(abs(a - b) for a, b in zip(p, ref)) < 1e-12


def test_mittelwerte_und_variationskoeffizient_aus_der_verteilung():
    ln10 = M.get_model("ln10")
    p = _scipy_pmf(8.0, 1.0)
    mean_items = sum(k * q for k, q in zip(range(1, 201), p))
    svc = [20.0 + 3.0 * k for k in range(1, 201)]
    m1 = sum(s * q for s, q in zip(svc, p))
    m2 = sum(s * s * q for s, q in zip(svc, p))
    assert ln10.mean_items == pytest.approx(mean_items, rel=1e-12) and ln10.mean_s == pytest.approx(m1, rel=1e-12)
    assert ln10.cv2 == pytest.approx(m2 / m1**2 - 1.0, rel=1e-10)
    assert M.get_model("exp").mean_s == 60.0 and M.get_model("exp").cv2 == 1.0


def test_ziehungen_folgen_der_verteilung():
    model = M.get_model("ln10")
    p = _scipy_pmf(8.0, 1.0)
    rng = R.Stream(11)
    n = 200_000
    k_draw = [model.draw(rng)[0] for _ in range(n)]
    for k0 in (3, 8, 20):
        share = sum(1 for k in k_draw if k <= k0) / n
        exact = sum(p[:k0])
        se = math.sqrt(exact * (1 - exact) / n)
        assert abs(share - exact) <= 4 * se, (k0, share, exact)
    sd = math.sqrt(sum(k * k * q for k, q in zip(range(1, 201), p)) - model.mean_items**2)
    assert abs(sum(k_draw) / n - model.mean_items) <= 4 * sd / math.sqrt(n)
    assert min(k_draw) >= 1 and max(k_draw) <= 200


def test_exponentielle_bedienzeit_hat_mittel_60():
    rng = R.Stream(5)
    x = [M.get_model("exp").draw(rng)[1] for _ in range(100_000)]
    assert abs(sum(x) / len(x) - 60.0) <= 4 * 60.0 / math.sqrt(len(x))
    share_above_mean = sum(1 for v in x if v > 60.0) / len(x)
    assert abs(share_above_mean - math.exp(-1)) <= 4 * math.sqrt(math.exp(-1) * (1 - math.exp(-1)) / len(x))


def test_fast_log_gegen_dezimalrechnung():
    rng = random.Random(1)
    for _ in range(2000):
        x = math.exp(rng.uniform(-27.0, 7.0))
        assert R.fast_log(x) == pytest.approx(exact_log(x), rel=1e-13, abs=1e-15)
    assert R.fast_log(1.0) == 0.0
    assert R.fast_log(math.e) == pytest.approx(1.0, rel=1e-15)
    assert R.fast_log(0.5) == pytest.approx(-math.log(2.0), rel=1e-15)


def test_normalzahlen_momente_und_verteilungsfunktion():
    rng = R.Stream(21)
    n = 200_000
    z = [rng.normal() for _ in range(n)]
    mean = sum(z) / n
    var = sum((v - mean) ** 2 for v in z) / (n - 1)
    assert abs(mean) <= 4 / math.sqrt(n) and abs(var - 1.0) <= 4 * math.sqrt(2.0 / n)
    share = sum(1 for v in z if v <= 1.0) / n          # Φ(1) = 0,8413447461
    assert abs(share - 0.8413447461) <= 4 * math.sqrt(0.8413447461 * (1 - 0.8413447461) / n)
    kurt = sum((v - mean) ** 4 for v in z) / n / var**2
    assert abs(kurt - 3.0) <= 0.1


def test_splitmix64_gegen_unabhaengige_ganzzahlrechnung_und_vorlage():
    def ref(seed, count):
        state, out = seed, []
        for _ in range(count):
            state = (state + 0x9E3779B97F4A7C15) % 2**64
            z = state
            z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) % 2**64
            z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) % 2**64
            out.append(z ^ (z >> 31))
        return out

    g = SplitMix64(1234567)
    assert [g.next_u64() for _ in range(200)] == ref(1234567, 200)
    g = SplitMix64(1234567)
    assert [g.next_u64() for _ in range(3)] == [6457827717110365317, 3203168211198807973, 9817491932198370423]   # bekannte Ausgabe der Referenz bei Seed 1234567
    u = SplitMix64(9).random()
    assert 0.0 <= u < 1.0


def test_rng_datei_ist_die_unveraenderte_vorlage():
    template = ROOT.parent / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"
    if not template.exists():
        pytest.skip("Vorlage nicht im Arbeitsbaum (CI)")
    assert (ROOT / "slw_rng.py").read_bytes() == template.read_bytes()


def test_gleicher_zufalls_seed_gleiche_eingaben_anderer_seed_andere():
    model = M.get_model("ln10")
    a = M.make_inputs(model, 0.9, 4, 500, 17)
    b = M.make_inputs(model, 0.9, 4, 500, 17)
    c = M.make_inputs(model, 0.9, 4, 500, 18)
    assert a.arr == b.arr and a.items == b.items and a.u == b.u and a.uf == b.uf
    assert a.arr != c.arr
    assert all(x < y for x, y in zip(a.arr, a.arr[1:]))                  # Ankunftszeiten wachsen
    lam = 0.9 * 4 / model.mean_s
    assert abs(a.arr[-1] / 500 - 1 / lam) < 0.2 / lam                    # mittlere Zwischenankunftszeit ≈ 1/λ (grobes Band bei 500 Kunden)
