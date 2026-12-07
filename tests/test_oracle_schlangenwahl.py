"""Orakel-Tests (unabhängiger Rechenweg, ORACLE-PLAYBOOK §2): Warteschlangen. Alle Orakel bestimmen die Größe aus den Annahmen neu, nicht mit der Funktion der Demo.

1. Erlang C (Erlang-B-Rekursion der Demo) gegen die Geburts-Sterbe-Kette (Wahrscheinlichkeiten, Little) bis c = 200.
2. Zufallszuteilung (Simulation) gegen M/M/1 (exponentiell) und gegen Pollaczek-Chintschin (Warenkorb).
3. Wahl nach Köpfen bei c = 2 und c = 3 gegen die **gelöste** (abgeschnittene) Markov-Kette über die Längenvektoren.
4. Restarbeit-Wahl gegen eine zweite Umsetzung mit expliziten Schlangen und gegen die gemeinsame Schlange (Lauf für Lauf gleich).
5. Wechseln gegen eine zweite Umsetzung mit Schlangenlisten, ohne Heap, nach der Definition.
6. Gemeinsame Schlange (Kiefer-Wolfowitz) gegen eine explizite Ereignissimulation mit c Kassen.
Die Simulationen laufen mit festen Zufalls-Seeds und sind deshalb deterministisch; Toleranzen: höchstens 3,5 Standardfehler über die Läufe."""

import random
from collections import deque

import pytest

import slw_exact as X
import slw_model as M
import slw_sim as S
import slw_stats as T


# ---------------------------------------------------------------------------------------------------------------------------------------------
# 1. Erlang C gegen die Geburts-Sterbe-Kette
# ---------------------------------------------------------------------------------------------------------------------------------------------
def chain_wq(c: int, a: float, mean_s: float) -> float:
    """Wartezeit M/M/c aus der Kette: p_n ∝ a^n/n! für n ≤ c, danach geometrisch mit ρ; Lq = Σ (n − c) p_n, Wq = Lq / λ (Little)."""
    rho = a / c
    p = [1.0]
    for n in range(1, c + 1):
        p.append(p[-1] * a / n)
    n_extra = int(60 / (1 - rho)) + 200
    for _ in range(n_extra):
        p.append(p[-1] * rho)
    z = sum(p)
    lq = sum((n - c) * p[n] for n in range(c + 1, len(p))) / z
    return lq / (a / mean_s)


@pytest.mark.parametrize("c", [1, 2, 4, 10, 50, 200])
@pytest.mark.parametrize("rho", [0.8, 0.9, 0.95])
def test_erlang_c_gegen_die_kette(c, rho):
    a = rho * c
    assert X.erlang_c_wq(c, a / 60.0, 60.0) == pytest.approx(chain_wq(c, a, 60.0), rel=1e-6)


def test_erlang_c_randfaelle():
    assert X.erlang_c(1, 0.5) == pytest.approx(0.5)                    # M/M/1: Wartewahrscheinlichkeit = ρ
    assert X.erlang_c_wq(3, 3.0 / 60.0, 60.0) == float("inf")           # a = c: nicht stabil
    assert X.erlang_c(5, 0.0) == pytest.approx(0.0)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# 2. Zufallszuteilung
# ---------------------------------------------------------------------------------------------------------------------------------------------
def _runs(model_name, rho, c, n, seeds, fn):
    model = M.get_model(model_name)
    out = []
    for seed in seeds:
        inp = M.make_inputs(model, rho, c, n, seed)
        w = fn(model, inp)
        b = int(0.1 * n)
        out.append(sum(w[b:]) / (n - b))
    return out


@pytest.mark.parametrize("model_name,c", [("exp", 1), ("exp", 2), ("ln10", 2)])
def test_zufall_gegen_mm1_bzw_pollaczek_chintschin(model_name, c):
    rho = 0.7
    model = M.get_model(model_name)
    runs = _runs(model_name, rho, c, 40000, range(3000, 3010), lambda m, inp: S.sim_lanes("random", c, inp.arr, inp.items, inp.svc, inp.u)[0])
    exact = X.mm1_wq(rho, model.mean_s) if model_name == "exp" else X.pk_wq(rho, model.mean_s, model.cv2)
    m, se = T.mean(runs), T.se(runs)
    assert abs(m - exact) <= 3.5 * se, (m, se, exact)
    if model_name == "exp":
        assert X.pk_wq(rho, 60.0, 1.0) == pytest.approx(X.mm1_wq(rho, 60.0))   # PK mit cv² = 1 ist M/M/1


# ---------------------------------------------------------------------------------------------------------------------------------------------
# 3. Köpfe gegen die gelöste Markov-Kette (c = 2, 3)
# ---------------------------------------------------------------------------------------------------------------------------------------------
def jsq_chain_wq(c: int, rho: float, mean_s: float, nmax: int) -> float:
    """Wahl nach Köpfen (Join the Shortest Queue, zufälliger Gleichstand) bei exponentieller Bedienzeit: Zustand = absteigend sortierter Längenvektor, Kette bis zur Länge
    nmax je Schlange abgeschnitten, Gleichgewicht gelöst (dünn besetztes lineares System). Wq = E[Σ_j max(n_j − 1, 0)] / λ (Little)."""
    sp = pytest.importorskip("scipy.sparse")
    spla = pytest.importorskip("scipy.sparse.linalg")
    lam, mu = rho * c / mean_s, 1.0 / mean_s
    states = []

    def gen(prefix, hi, left):
        if left == 0:
            states.append(tuple(prefix))
            return
        for v in range(hi, -1, -1):
            gen(prefix + [v], v, left - 1)

    gen([], nmax, c)
    index = {s: i for i, s in enumerate(states)}
    rows, cols, vals = [], [], []
    for s in states:
        i = index[s]
        out = 0.0
        m = min(s)
        shortest = [j for j in range(c) if s[j] == m]
        if m < nmax:
            for j in shortest:                               # Ankunft: eine der kürzesten gleichwahrscheinlich
                t = list(s)
                t[j] += 1
                t = tuple(sorted(t, reverse=True))
                rows.append(index[t])
                cols.append(i)
                vals.append(lam / len(shortest))
                out += lam / len(shortest)
        for j in range(c):                                   # Abgang: jede besetzte Kasse mit Rate μ
            if s[j] > 0:
                t = list(s)
                t[j] -= 1
                t = tuple(sorted(t, reverse=True))
                rows.append(index[t])
                cols.append(i)
                vals.append(mu)
                out += mu
        rows.append(i)
        cols.append(i)
        vals.append(-out)
    n = len(states)
    q = sp.csc_matrix((vals, (rows, cols)), shape=(n, n))
    q = q.tolil()
    q[0, :] = 1.0                                            # Normierung ersetzt eine Gleichung
    rhs = [0.0] * n
    rhs[0] = 1.0
    pi = spla.spsolve(q.tocsc(), rhs)
    lq = sum(pi[index[s]] * sum(max(v - 1, 0) for v in s) for s in states)
    return lq / lam


@pytest.mark.parametrize("c,rho,nmax", [(2, 0.7, 70), (3, 0.6, 40)])
def test_koepfe_gegen_die_gelöste_markov_kette(c, rho, nmax):
    pytest.importorskip("scipy")
    exact = jsq_chain_wq(c, rho, 60.0, nmax)
    runs = _runs("exp", rho, c, 40000, range(4000, 4008), lambda m, inp: S.sim_lanes("heads", c, inp.arr, inp.items, inp.svc, inp.u)[0])
    m, se = T.mean(runs), T.se(runs)
    assert abs(m - exact) <= 3.5 * se, (m, se, exact)
    pooled = X.erlang_c_wq(c, rho * c / 60.0, 60.0)
    assert exact > pooled                                    # Köpfe warten länger als die gemeinsame Schlange


def test_jsq_kette_fuer_eine_kasse_ist_mm1():
    assert jsq_chain_wq(1, 0.5, 60.0, 80) == pytest.approx(X.mm1_wq(0.5, 60.0), rel=1e-9)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# 4. Restarbeit-Wahl: zweite Umsetzung und Gleichheit mit der gemeinsamen Schlange
# ---------------------------------------------------------------------------------------------------------------------------------------------
def explicit_workload(c, arr, svc):
    """Zweite Umsetzung: explizite Schlangen (Listen der Kundennummern), Restarbeit je Schlange aus dem Inhalt; Gleichstand: kleinste Kassennummer."""
    lanes = [deque() for _ in range(c)]
    start = {}
    wait = []
    for i, t in enumerate(arr):
        for q in lanes:
            while q and start[q[0]] + svc[q[0]] <= t:
                q.popleft()
        work = []
        for q in lanes:
            work.append(0.0 if not q else start[q[0]] + svc[q[0]] - t + sum(svc[x] for x in list(q)[1:]))
        j = work.index(min(work))
        start[i] = t + work[j]
        wait.append(work[j])
        lanes[j].append(i)
    return wait


def _random_instance(rng, c, n):
    t = 0.0
    arr, items = [], []
    for _ in range(n):
        t += rng.expovariate(1.0 / 20.0)
        arr.append(t)
        items.append(rng.randint(1, 40))
    svc = [20.0 + 3.0 * k for k in items]
    return arr, items, svc


@pytest.mark.parametrize("c", [1, 2, 3, 5])
def test_restarbeit_ist_die_gemeinsame_schlange_lauf_fuer_lauf(c):
    rng = random.Random(c)
    for _ in range(25):
        arr, items, svc = _random_instance(rng, c, 120)
        u = [rng.random() for _ in arr]
        w = S.sim_lanes("workload", c, arr, items, svc, u)[0]
        pooled = S.sim_pooled(c, arr, svc)
        assert w == pytest.approx(pooled, abs=1e-9)
        assert explicit_workload(c, arr, svc) == pytest.approx(pooled, abs=1e-6)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# 5. Wechseln: zweite Umsetzung ohne Heap
# ---------------------------------------------------------------------------------------------------------------------------------------------
def explicit_jockey(c, arr, svc, u, attentive):
    """Zweite Umsetzung nach der Definition: ein Ereignis nach dem anderen (frühester Abgang gegen nächste Ankunft, Abgang zuerst bei Gleichzeitigkeit), Schlangen als Listen,
    Abgangszeit jeder Kasse aus dem Beginn des Bedienten. Nach jedem Ereignis wird umgestellt, solange längste minus kürzeste ≥ 2 (kleinste Kassennummer unter den
    längsten bzw. kürzesten) und die längste Schlange einen wartenden aufmerksamen Kunden hat (der letzte wechselt ans Ende der kürzesten)."""
    n = len(arr)
    lanes = [[] for _ in range(c)]
    begin = {}
    nxt = 0

    def set_begin(j, now):
        if lanes[j] and lanes[j][0] not in begin:
            begin[lanes[j][0]] = now

    def rebalance(now):
        while True:
            lens = [len(q) for q in lanes]
            jmax = min(j for j in range(c) if lens[j] == max(lens))
            jmin = min(j for j in range(c) if lens[j] == min(lens))
            if lens[jmax] - lens[jmin] < 2:
                return
            cand = [p for p in range(1, len(lanes[jmax])) if attentive[lanes[jmax][p]]]
            if not cand:
                return
            cust = lanes[jmax].pop(cand[-1])
            lanes[jmin].append(cust)
            set_begin(jmin, now)

    while nxt < n or any(lanes):
        deps = [(begin[q[0]] + svc[q[0]], j) for j, q in enumerate(lanes) if q]
        td = min(deps) if deps else None
        if nxt < n and (td is None or arr[nxt] < td[0]):
            now = arr[nxt]
            lens = [len(q) for q in lanes]
            cands = [j for j in range(c) if lens[j] == min(lens)]
            j = cands[int(u[nxt] * len(cands))]
            lanes[j].append(nxt)
            set_begin(j, now)
            nxt += 1
            rebalance(now)
        else:
            now, j = td
            lanes[j].pop(0)
            set_begin(j, now)
            rebalance(now)
    return [begin[i] - arr[i] for i in range(n)]


@pytest.mark.parametrize("c", [2, 3, 4])
@pytest.mark.parametrize("q", [1.0, 0.5])
def test_wechseln_gegen_zweite_umsetzung(c, q):
    rng = random.Random(100 * c + int(10 * q))
    for _ in range(20):
        arr, items, svc = _random_instance(rng, c, 90)
        u = [rng.random() for _ in arr]
        flag = [rng.random() < q for _ in arr]
        w, moves = S.sim_jockey(c, arr, svc, u, flag)
        assert w == pytest.approx(explicit_jockey(c, arr, svc, u, flag), abs=1e-6)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# 6. Gemeinsame Schlange: explizite Ereignissimulation
# ---------------------------------------------------------------------------------------------------------------------------------------------
def explicit_pooled(c, arr, svc):
    free_at = [0.0] * c
    wait = []
    for t, s in zip(arr, svc):
        j = free_at.index(min(free_at))          # die Kasse, die am frühesten frei wird (FCFS, ein Kunde nach dem anderen)
        start = max(t, free_at[j])
        wait.append(start - t)
        free_at[j] = start + s
    return wait


@pytest.mark.parametrize("c", [1, 2, 3, 7])
def test_gemeinsame_schlange_gegen_explizite_simulation(c):
    rng = random.Random(7 * c)
    for _ in range(20):
        arr, items, svc = _random_instance(rng, c, 150)
        assert S.sim_pooled(c, arr, svc) == pytest.approx(explicit_pooled(c, arr, svc), abs=1e-9)
