"""Handbeispiele, von Hand gerechnet (Zeiteinheit Sekunden, Bedienzeit 20 s + 3 s je Artikel, Gleichstände: kleinere Kassennummer).

Beispiel 1: fünf Kunden (Ankunft/Artikel) K1 (0/30), K2 (10/2), K3 (20/2), K4 (40/2), K5 (45/10), zwei Kassen A und B.
  Bedienzeiten: 110, 26, 26, 26, 50 s.
  Köpfe: K1 -> A (0 bis 110); K2 -> B (10 bis 36); K3 (t = 20): A hat 1 Kunden, B hat 1 Kunden, Gleichstand -> A, hinter K1: Beginn 110, wartet 90;
         K4 (t = 40): A hat 2, B hat 0 (K2 ging um 36) -> B, Beginn 40, wartet 0; K5 (t = 45): A hat 2, B hat 1 (K4 bis 66) -> B, Beginn 66, wartet 21.
  Artikel: K3 sieht A = 30 Artikel, B = 2 -> B: Beginn 36, wartet 16, Ende 62; K4 (t = 40): A = 30, B = 2 -> B, Beginn 62, wartet 22, Ende 88;
         K5 (t = 45): A = 30, B = 2 + 2 = 4 -> B: Beginn 88, wartet 43.
  Gemeinsame Schlange: die Kassen werden um 110 (A) und 36 (B) frei: K3 36 (wartet 16), K4 62 (22), K5 88 (43): dieselben Zahlen wie bei den Artikeln.
  Wechseln: K3 steht ab t = 20 hinter K1 (A 2 Kunden, B 1: Unterschied 1). Um t = 36 geht K2, B ist leer, A hat 2 Kunden: Unterschied 2, K3 wechselt nach B
         (Beginn 36, Ende 62, wartet 16). K4 (t = 40): A = 1 (K1), B = 1 (K3): Gleichstand -> A, Beginn 110, wartet 70. K5 (t = 45): A = 2, B = 1 -> B, Beginn 62, wartet 17.
Beispiel 2: K1 (0/30, noch 10 s bei t = 100), K2 (60/12, noch 16 s), K3 (100/1): Köpfe 10 s, Artikel 16 s, Restarbeit 10 s.
"""

import math

import pytest

import slw_exact as X
import slw_sim as S
from slw_exact import loads_from_distribution


def _all(hand):
    arr, items, svc, u = hand
    return {
        "koepfe": S.sim_lanes("heads", 2, arr, items, svc, u)[0],
        "artikel": S.sim_lanes("items", 2, arr, items, svc, u)[0],
        "gemeinsam": S.sim_pooled(2, arr, svc),
        "restarbeit": S.sim_lanes("workload", 2, arr, items, svc, u)[0],
        "wechseln": S.sim_jockey(2, arr, svc, u, [True] * len(arr))[0],
    }


def test_beispiel1_koepfe_artikel_gemeinsam_restarbeit_wechseln(hand1):
    r = _all(hand1)
    assert r["koepfe"] == pytest.approx([0, 0, 90, 0, 21]) and sum(r["koepfe"]) == pytest.approx(111)
    assert r["artikel"] == pytest.approx([0, 0, 16, 22, 43]) and sum(r["artikel"]) == pytest.approx(81)
    assert r["gemeinsam"] == pytest.approx([0, 0, 16, 22, 43])
    assert r["restarbeit"] == pytest.approx(r["gemeinsam"])
    assert r["wechseln"] == pytest.approx([0, 0, 16, 70, 17]) and sum(r["wechseln"]) == pytest.approx(103)


def test_beispiel1_wechseln_liegt_zwischen_koepfen_und_gemeinsam_nur_im_mittel_nicht_je_kunde(hand1):
    r = _all(hand1)
    assert sum(r["gemeinsam"]) < sum(r["wechseln"]) < sum(r["koepfe"])
    assert r["wechseln"][3] > r["gemeinsam"][3]       # K4 zahlt dafür: 70 s statt 22 s


def test_beispiel1_mit_zaehlzeitpunkt_und_zaehleinheit(hand1):
    arr, items, svc, u = hand1
    assert svc == [110, 26, 26, 26, 50]               # Bedienzeit = 20 + 3·Artikel
    w = S.sim_lanes("heads", 2, arr, items, svc, u)[0]
    # Zähleinheit: Wartezeit = Beginn − Ankunft, nicht Verweilzeit: K3 beginnt um 110, kommt um 20: 90
    assert w[2] == 90 and arr[2] + w[2] == 110


def test_beispiel2_die_artikelzahl_taeuscht(hand2):
    r = _all(hand2)
    assert r["koepfe"] == pytest.approx([0, 0, 10])
    assert r["artikel"] == pytest.approx([0, 0, 16])
    assert r["gemeinsam"] == pytest.approx([0, 0, 10]) and r["restarbeit"] == pytest.approx([0, 0, 10])
    assert r["wechseln"] == pytest.approx([0, 0, 10])


def test_beispiel3_erlang_c_fuer_zwei_kassen_von_hand_und_ueber_die_kette():
    a, es = 1.6, 60.0                                  # ρ = 0,8
    c_hand = (a * a / 2 / (1 - 0.8)) / (1 + a + a * a / 2 / (1 - 0.8))
    assert c_hand == pytest.approx(6.4 / 9)           # 0,7111
    wq_hand = c_hand * es / (2 - a)
    assert wq_hand == pytest.approx(106.6666666667)
    assert X.erlang_c_wq(2, a / es, es) == pytest.approx(wq_hand)
    # zweiter Weg: Geburts-Sterbe-Kette mit Sterberate min(n, 2)·μ; Lq = 2ρ³/(1−ρ²)
    p = [1.0]
    for n in range(1, 400):
        p.append(p[-1] * a / min(n, 2))
    z = sum(p)
    lq = sum((n - 2) * p[n] / z for n in range(2, 400))
    assert lq == pytest.approx(2 * 0.8**3 / (1 - 0.8**2))
    assert lq / (a / es) == pytest.approx(wq_hand)    # Little


def test_beispiel4_langsamere_bediener_von_hand():
    rho2 = 0.84                                        # f = 1,05: 0,8 · 1,05
    lq = 2 * rho2**3 / (1 - rho2**2)
    wq = lq / (1.6 / 60.0)
    assert lq == pytest.approx(4.02652, abs=1e-4) and wq == pytest.approx(150.99, abs=0.01)
    assert X.erlang_c_wq(2, 1.6 / 60.0, 63.0) == pytest.approx(wq)


def test_beispiel5_last_der_strikten_express_kasse_von_hand():
    ks, p, svc = (5, 40), (0.5, 0.5), (35.0, 140.0)    # Mittel 87,5 s
    lam = 0.8 * 4 / 87.5
    ex, nl = loads_from_distribution(ks, p, svc, 0.8, 4, 10, 1, True)
    assert ex == pytest.approx(lam * 0.5 * 35) and ex == pytest.approx(0.64)
    assert nl == pytest.approx(70 * lam / 3) and nl == pytest.approx(0.853333, abs=1e-5)
    assert (ex + 3 * nl) / 4 == pytest.approx(0.8)     # Mittel der Lasten gleich ρ
    ex2, nl2 = loads_from_distribution(ks, p, svc, 0.96, 4, 10, 1, True)
    assert nl2 == pytest.approx(1.024) and nl2 > 1.0 and math.isclose(ex2, 0.768)   # Last 1,024: überlastet


def test_beispiel6_kipp_faktor_c2_rho09_gegen_zufall():
    # Zufall: ρ·E[S]/(1−ρ) = 9 E[S] bei ρ = 0,9; die gemeinsame Schlange mit Bedienzeit f·E[S] wartet für c = 2 genauso lang bei f* = 1,0514 (Erlang C, Bisektion)
    f = X.tipping_factor_vs_random(2, 0.9)
    assert 1.0 - 1.0 / f == pytest.approx(0.0489, abs=5e-5)
    assert X.erlang_c_wq(2, 0.9 * 2, f) == pytest.approx(X.mm1_wq(0.9, 1.0), rel=1e-9)
