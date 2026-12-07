"""Eigenschaftstests der Simulation: Dinge, die für jede Instanz gelten müssen (aus der Definition, nicht aus Messungen)."""

import random

import pytest

import slw_model as M
import slw_sim as S


def _instance(seed, n=150, mean_gap=18.0, max_items=40):
    rng = random.Random(seed)
    t, arr, items = 0.0, [], []
    for _ in range(n):
        t += rng.expovariate(1.0 / mean_gap)
        arr.append(t)
        items.append(rng.randint(1, max_items))
    svc = [20.0 + 3.0 * k for k in items]
    u = [rng.random() for _ in arr]
    return arr, items, svc, u


def _all_waits(c, arr, items, svc, u):
    flag = [True] * len(arr)
    out = {
        "heads": S.sim_lanes("heads", c, arr, items, svc, u)[0],
        "items": S.sim_lanes("items", c, arr, items, svc, u)[0],
        "random": S.sim_lanes("random", c, arr, items, svc, u)[0],
        "workload": S.sim_lanes("workload", c, arr, items, svc, u)[0],
        "pooled": S.sim_pooled(c, arr, svc),
        "jockey": S.sim_jockey(c, arr, svc, u, flag)[0],
    }
    if c >= 2:
        out["express_free"] = S.sim_lanes("express", c, arr, items, svc, u, k=10, n_exp=1, strict=False)[0]
        out["priority"] = S.sim_pooled_priority(c, arr, svc, [k <= 10 for k in items])
    return out


@pytest.mark.parametrize("c", [1, 2, 3, 6])
def test_wartezeit_nie_negativ_und_nie_vor_der_ankunft_bedient(c):
    for seed in range(8):
        arr, items, svc, u = _instance(seed * 10 + c)
        for name, w in _all_waits(c, arr, items, svc, u).items():
            assert len(w) == len(arr) and min(w) >= 0.0, name


def _max_concurrent(arr, w, svc):
    ev = []
    for a, x, s in zip(arr, w, svc):
        ev.append((a + x, 1))
        ev.append((a + x + s - 1e-9, -1))     # Beginn = Ankunft + Wartezeit rundet um ein Ulp (a + (letztes Ende − a) ≠ letztes Ende): Toleranz 1e-9 s
    ev.sort(key=lambda e: (e[0], e[1]))       # Ende vor Beginn bei Gleichzeitigkeit
    cur = best = 0
    for _, d in ev:
        cur += d
        best = max(best, cur)
    return best


@pytest.mark.parametrize("c", [1, 2, 3, 6])
def test_nie_mehr_als_c_kunden_gleichzeitig_in_bedienung(c):
    for seed in range(8):
        arr, items, svc, u = _instance(seed + 100 * c)
        for name, w in _all_waits(c, arr, items, svc, u).items():
            assert _max_concurrent(arr, w, svc) <= c, name


def _in_service(arr, w, svc, t):
    return sum(1 for a, x, s in zip(arr, w, svc) if a + x <= t < a + x + s)


@pytest.mark.parametrize("c", [2, 3, 5])
def test_arbeitserhaltung_keine_freie_kasse_bei_wartenden_fuer_gemeinsam_restarbeit_und_wechseln(c):
    """Wartet ein Kunde (Mitte seines Wartens), sind alle c Kassen besetzt. Gilt für die gemeinsame Schlange, die Restarbeit-Wahl und das Wechseln (alle aufmerksam)."""
    for seed in range(8):
        arr, items, svc, u = _instance(seed + 31 * c, mean_gap=12.0)
        waits = _all_waits(c, arr, items, svc, u)
        for name in ("pooled", "workload", "jockey"):
            w = waits[name]
            for a, x in zip(arr, w):
                if x > 1e-9:
                    assert _in_service(arr, w, svc, a + x / 2) == c, (name, seed)


def test_ohne_arbeitserhaltung_koepfe_lassen_kassen_leer_obwohl_andere_warten():
    """Gegenstück: Die Wahl nach Köpfen ist nicht arbeitserhaltend (das ist die Ursache der Mehrwartezeit); in einer kleinen Instanz findet sich eine freie Kasse bei Wartenden."""
    found = False
    for seed in range(20):
        arr, items, svc, u = _instance(seed, n=200, mean_gap=45.0)      # mittlere Bedienzeit 20 + 3 · 20,5 = 81,5 s: Last je Kasse 0,91 (bei mean_gap 8 s wäre jede Schlange immer lang)
        w = S.sim_lanes("heads", 2, arr, items, svc, u)[0]
        for a, x in zip(arr, w):
            if x > 1e-9 and _in_service(arr, w, svc, a + x / 2) < 2:
                found = True
                break
        if found:
            break
    assert found


@pytest.mark.parametrize("policy", ["heads", "items", "workload", "random"])
def test_eine_kasse_alle_regeln_gleich(policy):
    arr, items, svc, u = _instance(5)
    ref = S.sim_pooled(1, arr, svc)
    assert S.sim_lanes(policy, 1, arr, items, svc, u)[0] == pytest.approx(ref, abs=1e-9)
    assert S.sim_jockey(1, arr, svc, u, [True] * len(arr))[0] == pytest.approx(ref, abs=1e-9)
    assert S.sim_pooled_priority(1, arr, svc, [False] * len(arr)) == pytest.approx(ref, abs=1e-9)


def test_anteil_null_beim_wechseln_ist_nur_koepfe_lauf_fuer_lauf():
    for c in (2, 4):
        arr, items, svc, u = _instance(c, n=200)
        w, moves = S.sim_jockey(c, arr, svc, u, [False] * len(arr))
        assert moves == 0 and w == pytest.approx(S.sim_lanes("heads", c, arr, items, svc, u)[0], abs=1e-9)


def test_artikelregel_ist_koepfe_wenn_die_artikelzahl_ein_platzhalter_ist():
    arr, _, svc, u = _instance(2)
    ones = [1] * len(arr)
    assert S.sim_lanes("items", 3, arr, ones, svc, u)[0] == S.sim_lanes("heads", 3, arr, ones, svc, u)[0]


def test_exponentielle_bedienzeit_hat_platzhalter_artikel():
    inp = M.make_inputs(M.get_model("exp"), 0.8, 3, 400, 1)
    assert set(inp.items) == {1}
    w_i = S.sim_lanes("items", 3, inp.arr, inp.items, inp.svc, inp.u)[0]
    w_h = S.sim_lanes("heads", 3, inp.arr, inp.items, inp.svc, inp.u)[0]
    assert w_i == w_h


def test_schaetzfehler_null_ist_die_gemeinsame_schlange_und_grosser_fehler_ist_nicht_besser_im_mittel():
    import slw_random as R
    model = M.get_model("ln10")
    inp = M.make_inputs(model, 0.9, 4, 6000, 77)
    pooled = S.sim_pooled(4, inp.arr, inp.svc)
    assert S.sim_lanes("workload", 4, inp.arr, inp.items, inp.svc, inp.u, noise=R.Stream(1), sigma=0.0)[0] == pytest.approx(pooled, abs=1e-9)
    means = []
    for sigma in (0.5, 4.0):
        w = S.sim_lanes("workload", 4, inp.arr, inp.items, inp.svc, inp.u, noise=R.Stream(1), sigma=sigma)[0]
        means.append(sum(w) / len(w))
    assert means[1] > sum(pooled) / len(pooled)           # σ = 4 wartet im Mittel länger als die gemeinsame Schlange (eine Aussage über diese 6000 Kunden, kein Satz)


def test_express_strikt_mit_grenze_ueber_allen_koerben_ist_ein_system_aus_n_express_kassen():
    arr, items, svc, u = _instance(9, n=200, max_items=40)
    w = S.sim_lanes("express", 4, arr, items, svc, u, k=200, n_exp=2, strict=True)[0]
    assert w == S.sim_lanes("heads", 2, arr, items, svc, u)[0]      # alle Kunden klein: nur die zwei Express-Kassen bedienen


def test_express_frei_ohne_kleine_ist_ein_system_aus_den_normalen_kassen():
    arr, items, svc, u = _instance(10, n=200)
    w = S.sim_lanes("express", 5, arr, items, svc, u, k=0, n_exp=2, strict=False)[0]
    assert w == S.sim_lanes("heads", 3, arr, items, svc, u)[0]       # alle Kunden groß: nur die drei normalen Kassen


def test_vorfahrt_ohne_oder_mit_nur_kleinen_ist_die_gemeinsame_schlange():
    arr, items, svc, u = _instance(11, n=200)
    pooled = S.sim_pooled(3, arr, svc)
    assert S.sim_pooled_priority(3, arr, svc, [True] * len(arr)) == pytest.approx(pooled, abs=1e-9)
    assert S.sim_pooled_priority(3, arr, svc, [False] * len(arr)) == pytest.approx(pooled, abs=1e-9)


def test_vorfahrt_kleine_warten_im_mittel_weniger_als_in_der_gemeinsamen_schlange():
    model = M.get_model("ln10")
    inp = M.make_inputs(model, 0.9, 4, 20000, 3)
    small = [k <= 10 for k in inp.items]
    w = S.sim_pooled_priority(4, inp.arr, inp.svc, small)
    pooled = S.sim_pooled(4, inp.arr, inp.svc)
    ws = [x for x, s in zip(w, small) if s]
    ps = [x for x, s in zip(pooled, small) if s]
    assert sum(ws) / len(ws) < sum(ps) / len(ps)


def test_rueckblick_ist_bei_einer_kasse_und_bei_restarbeit_nie_wahr():
    arr, items, svc, u = _instance(12)
    assert not any(S.sim_lanes("heads", 1, arr, items, svc, u)[1])
    assert not any(S.sim_lanes("workload", 3, arr, items, svc, u)[1])
    assert any(S.sim_lanes("heads", 3, arr, items, svc, u)[1])


def test_gepaarte_laeufe_teilen_ankuenfte_und_koerbe():
    model = M.get_model("ln15")
    a = M.make_inputs(model, 0.9, 6, 300, 5)
    b = M.make_inputs(model, 0.9, 6, 300, 5)
    assert (a.arr, a.items, a.svc) == (b.arr, b.items, b.svc)


@pytest.mark.parametrize("c", [2, 3, 6])
def test_gemeinsame_schlange_bedient_in_ankunftsreihenfolge_und_vorfahrt_nur_zwischen_den_klassen(c):
    for seed in range(8):
        arr, items, svc, u = _instance(seed + 7 * c, mean_gap=12.0)
        w = S.sim_pooled(c, arr, svc)
        starts = [a + x for a, x in zip(arr, w)]
        assert all(b >= a - 1e-9 for a, b in zip(starts, starts[1:])), "FCFS: Bedienbeginn in der Ankunftsreihenfolge"
        small = [k <= 10 for k in items]
        wp = S.sim_pooled_priority(c, arr, svc, small)
        sp = [a + x for a, x in zip(arr, wp)]
        for cls in (True, False):                     # innerhalb jeder Klasse FCFS
            ss = [t for t, s in zip(sp, small) if s == cls]
            assert all(b >= a - 1e-9 for a, b in zip(ss, ss[1:]))
