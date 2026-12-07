"""Simulation der Kassenschlangen: getrennte Schlangen mit verschiedenen Wahlregeln, Wechseln, Express-Spur und gemeinsame Schlange.

Zähleinheit: **Wartezeit** = Ankunft bis Beginn der Bedienung in Sekunden (die Bedienzeit zählt nicht mit). Jede Funktion bekommt dieselben Ankünfte,
Warenkörbe und Gleichverteilten (`slw_model.Inputs`), die Regeln sind also gepaart. Alle Schlangen sind FIFO; eine Kasse bedient einen Kunden nach dem anderen.

Gleichstandsregel (überall): Gibt es mehrere gleich gute Kassen, nimmt der Kunde die r-te davon (aufsteigend nach Kassennummer), r = ⌊u·Anzahl⌋ mit seiner
Gleichverteilten u. Beim Wechseln: längste bzw. kürzeste Schlange = kleinste Kassennummer unter den längsten bzw. kürzesten."""

import heapq
from collections import deque

from slw_random import fast_log


def _pick(values: list, m, u: float, lo: int = 0) -> int:
    """Index der r-ten Stelle (r = ⌊u·Anzahl⌋) in `values`, an der der Wert gleich `m` ist, gezählt ab Index `lo`."""
    count = values.count(m) if lo == 0 else values[lo:].count(m)
    r = int(u * count)
    j = lo - 1
    for _ in range(r + 1):
        j = values.index(m, j + 1)
    return j


def sim_pooled(c: int, arr: list, svc: list) -> list:
    """Eine gemeinsame FCFS-Schlange, c gleiche Bediener (Kiefer-Wolfowitz): der Kunde bekommt die früh frei werdende Kasse."""
    free = [0.0] * c
    wait = []
    heapreplace = heapq.heapreplace
    for t, s in zip(arr, svc):
        f = free[0]
        st = f if f > t else t
        wait.append(st - t)
        heapreplace(free, st + s)
    return wait


def sim_lanes(policy: str, c: int, arr: list, items: list, svc: list, u: list, *, noise=None, sigma: float = 0.0,
              k: int = 10, n_exp: int = 1, strict: bool = False):
    """Getrennte FCFS-Schlangen, Wahl nur bei der Ankunft (kein Wechseln).

    policy:
      'random'  : gleichverteilt zufällig (Kassennummer ⌊u·c⌋)
      'heads'   : Schlange mit den wenigsten Kunden (Bediener mitgezählt), Gleichstand nach der Regel oben
      'items'   : kleinste sichtbare Artikelsumme (der Bediente voll gezählt), Gleichstand nach der Regel oben
      'workload': kleinste **geschätzte** Restarbeit = wahre Restarbeit · exp(σ·Z) mit Z standardnormal je Kasse (Stream `noise`); σ = 0 ist die
                  wahre Restarbeit. Eine freie Kasse (Restarbeit 0) erkennt der Kunde immer; Normalzahlen werden nur gezogen, wenn keine Kasse frei ist,
                  je besetzter Kasse eine, in der Reihenfolge der Kassennummern.
      'express' : die Kassen 0..n_exp-1 sind Express-Kassen. Körbe bis k Artikel: strict=False in alle Kassen, strict=True nur in die Express-Kassen;
                  größere Körbe nur in die übrigen Kassen. Wahl innerhalb nach Köpfen.
    Rückgabe: (wait, regret): Wartezeiten und Rückblick (True, wenn die Wartezeit größer war als in der besten zulässigen anderen Schlange zum
    Ankunftszeitpunkt, bei bekannten Bedienzeiten der Wartenden)."""
    n = len(arr)
    last = [0.0] * c           # Zeitpunkt, zu dem die Schlange nach den bisher Zugewiesenen leer ist
    L = [0] * c                # Kunden je Schlange (Bediener mitgezählt)
    S = [0] * c                # Artikelsumme je Schlange (Bediener voll gezählt)
    dep: list = []
    heappop, heappush = heapq.heappop, heapq.heappush
    wait = [0.0] * n
    regret = [False] * n
    for i in range(n):
        t = arr[i]
        while dep and dep[0][0] <= t:
            _, j, it = heappop(dep)
            L[j] -= 1
            S[j] -= it
        lo, hi = 0, c
        if policy == "random":
            j = int(u[i] * c)
        elif policy == "heads":
            j = _pick(L, min(L), u[i])
        elif policy == "items":
            j = _pick(S, min(S), u[i])
        elif policy == "workload":
            r = [x - t if x > t else 0.0 for x in last]
            m = min(r)
            if m == 0.0 or sigma == 0.0:
                j = _pick(r, m, u[i])
            else:
                best = None
                j = 0
                for q in range(c):
                    key = fast_log(r[q]) + sigma * noise.normal()
                    if best is None or key < best:
                        best, j = key, q
        elif policy == "express":
            if items[i] <= k:
                lo, hi = (0, n_exp) if strict else (0, c)
            else:
                lo, hi = n_exp, c
            seg = L[lo:hi]
            j = lo + _pick(seg, min(seg), u[i])
        else:
            raise ValueError(policy)
        w = last[j] - t
        if w < 0.0:
            w = 0.0
        best_w = min(last[lo:hi]) - t
        if best_w < 0.0:
            best_w = 0.0
        if w > best_w + 1e-9:
            regret[i] = True
        wait[i] = w
        d = t + w + svc[i]
        last[j] = d
        L[j] += 1
        S[j] += items[i]
        heappush(dep, (d, j, items[i]))
    return wait, regret


def sim_jockey(c: int, arr: list, svc: list, u: list, attentive: list):
    """Wahl nach Köpfen bei der Ankunft; danach Wechseln. Nach jedem Ereignis (Ankunft, Abgang) wechselt, solange längste minus kürzeste Schlange ≥ 2 ist, der
    **letzte wartende aufmerksame** Kunde der längsten Schlange ans Ende der kürzesten (er verliert seinen Platz). Der Bediente wechselt nie. Hat die längste
    Schlange keinen wartenden aufmerksamen Kunden, bleibt es dabei. `attentive[i]`: True, wenn Kunde i aufmerksam ist.
    Rückgabe: (wait, moves) mit der Zahl der Wechsel insgesamt."""
    n = len(arr)
    lanes = [deque() for _ in range(c)]
    L = [0] * c
    start = [0.0] * n
    dep: list = []
    heappop, heappush = heapq.heappop, heapq.heappush
    moves = 0

    def begin(j, i, tm):
        start[i] = tm
        heappush(dep, (tm + svc[i], j))

    def rebalance(tm):
        nonlocal moves
        while True:
            jmax = L.index(max(L))
            jmin = L.index(min(L))
            if L[jmax] - L[jmin] < 2:
                return
            q = lanes[jmax]
            pos = -1
            for p in range(len(q) - 1, 0, -1):
                if attentive[q[p]]:
                    pos = p
                    break
            if pos < 0:
                return
            cust = q[pos]
            del q[pos]
            L[jmax] -= 1
            lanes[jmin].append(cust)
            L[jmin] += 1
            moves += 1
            if len(lanes[jmin]) == 1:
                begin(jmin, cust, tm)

    def depart(upto):
        while dep and dep[0][0] <= upto:
            td, j = heappop(dep)
            q = lanes[j]
            q.popleft()
            L[j] -= 1
            if q:
                begin(j, q[0], td)
            rebalance(td)

    for i in range(n):
        t = arr[i]
        depart(t)
        j = _pick(L, min(L), u[i])
        lanes[j].append(i)
        L[j] += 1
        if len(lanes[j]) == 1:
            begin(j, i, t)
        rebalance(t)
    depart(float("inf"))
    return [start[i] - arr[i] for i in range(n)], moves


def sim_pooled_priority(c: int, arr: list, svc: list, small: list) -> list:
    """Eine gemeinsame Schlange, c Bediener, **nicht unterbrechende Vorfahrt** für kleine Körbe: wartende Kleine (small[i]) vor Großen, innerhalb der Klasse FCFS."""
    n = len(arr)
    wait = [0.0] * n
    busy: list = []
    qs, ql = deque(), deque()
    nxt = 0
    heappop, heappush = heapq.heappop, heapq.heappush
    while nxt < n or busy or qs or ql:
        if nxt < n and (not busy or arr[nxt] <= busy[0]):
            t = arr[nxt]
            i = nxt
            nxt += 1
            if len(busy) < c:
                wait[i] = 0.0
                heappush(busy, t + svc[i])
            elif small[i]:
                qs.append(i)
            else:
                ql.append(i)
        else:
            td = heappop(busy)
            if qs or ql:
                i = qs.popleft() if qs else ql.popleft()
                wait[i] = td - arr[i]
                heappush(busy, td + svc[i])
    return wait
