"""Exakt gerechnete Größen (keine Simulation): Erlang C, Zufallszuteilung, Kipp-Faktor langsamerer Bediener, Last der Express-Kassen.

Alle Zeiten in Sekunden. a = λ·E[S] ist die angebotene Last in Erlang, ρ = a/c die Last je Kasse."""

import slw_model as M


def erlang_c(c: int, a: float) -> float:
    """Wartewahrscheinlichkeit der gemeinsamen Schlange M/M/c, über die stabile Erlang-B-Rekursion (gilt auch für c = 200)."""
    if a >= c:
        return 1.0
    b = 1.0
    for k in range(1, c + 1):
        b = a * b / (k + a * b)
    rho = a / c
    return b / (1.0 - rho * (1.0 - b))


def erlang_c_wq(c: int, lam: float, mean_s: float) -> float:
    """Mittlere Wartezeit der gemeinsamen Schlange M/M/c (exponentielle Bedienzeit mit Mittel mean_s), Ankunftsrate lam je Sekunde."""
    a = lam * mean_s
    if a >= c:
        return float("inf")
    return erlang_c(c, a) * mean_s / (c - a)


def mm1_wq(rho: float, mean_s: float) -> float:
    """Zufallszuteilung bei exponentieller Bedienzeit: je Kasse eine M/M/1-Schlange mit Last ρ."""
    return rho * mean_s / (1.0 - rho)


def pk_wq(rho: float, mean_s: float, cv2: float) -> float:
    """Zufallszuteilung bei beliebiger Bedienzeit (Pollaczek-Chintschin): Wq = ρ·E[S]·(1 + cv²) / (2 (1 − ρ)), je Kasse M/G/1."""
    return rho * mean_s * (1.0 + cv2) / (2.0 * (1.0 - rho))


def lambda_of(rho: float, c: int, mean_s: float) -> float:
    return rho * c / mean_s


def tipping_factor_vs_random(c: int, rho: float) -> float:
    """Wie viel länger darf die Bedienzeit in einer **gemeinsamen** Schlange sein (Faktor f auf E[S], gleiche Ankunftsrate), bis die mittlere Wartezeit der
    gemeinsamen Schlange so groß ist wie bei Zufallszuteilung auf die c Kassen mit Bedienzeit 1·E[S] (exponentiell, exakt)? Bisektion auf Erlang C."""
    mean_s = 1.0
    lam = rho * c / mean_s
    return _bisect_factor(lambda f: erlang_c_wq(c, lam, f * mean_s), mm1_wq(rho, mean_s), rho)


def tipping_factor_vs_wait(c: int, rho: float, target_wait_over_mean_s: float) -> float:
    """Kipp-Faktor gegen eine gegebene (gemessene) mittlere Wartezeit, ausgedrückt in Einheiten der Bedienzeit E[S]: der Faktor f, bei dem die
    gemeinsame Schlange M/M/c mit Bedienzeit f·E[S] genau diese Wartezeit hat (exponentielle Bedienzeit, gleiche Ankunftsrate)."""
    lam = rho * c
    return _bisect_factor(lambda f: erlang_c_wq(c, lam, f), target_wait_over_mean_s, rho)


def tipping_factor_vs_total(c: int, rho: float, target_total_over_mean_s: float) -> float:
    """Wie `tipping_factor_vs_wait`, aber an der **Gesamtzeit** (Wartezeit plus eigene Bedienzeit f·E[S]) gemessen."""
    lam = rho * c
    return _bisect_factor(lambda f: erlang_c_wq(c, lam, f) + f, target_total_over_mean_s, rho)


def _bisect_factor(fn, target: float, rho: float) -> float:
    lo, hi = 1.0, 1.0 / rho * (1.0 - 1e-12)   # bei f = 1/ρ ist die gemeinsame Schlange gerade instabil
    if fn(lo) >= target:
        return 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if fn(mid) < target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def loads_from_distribution(ks, p, svc, rho: float, c: int, k: int, n_exp: int, strict: bool) -> tuple[float | None, float]:
    """Last je Spur aus einer gegebenen Verteilung der Artikelzahlen (ks, Wahrscheinlichkeiten p, Bedienzeiten svc), Ankunftsrate aus ρ und c."""
    mean_s = sum(q * s for q, s in zip(p, svc))
    lam = rho * c / mean_s
    s_small = sum(q * s for kk, q, s in zip(ks, p, svc) if kk <= k)
    s_big = sum(q * s for kk, q, s in zip(ks, p, svc) if kk > k)
    normal = lam * s_big / (c - n_exp)
    express = lam * s_small / n_exp if strict else None
    return express, normal


def express_loads(model_name: str, rho: float, c: int, k: int, n_exp: int, strict: bool) -> tuple[float | None, float]:
    """Last je Kasse bei Express-Kassen, exakt aus der Verteilung der Warenkörbe. Rückgabe: (Last einer Express-Kasse, Last einer normalen Kasse).
    strict=True: Körbe bis k Artikel dürfen **nur** zu den Express-Kassen, größere nur zu den übrigen. strict=False (freie Express-Kasse): Die Last der Express-Kassen
    hängt dann an der Wahl nach Köpfen und ist nicht in einer Formel zu fassen (None); die normalen Kassen bekommen mindestens die Last der großen Körbe."""
    ks, p, svc = M.basket_distribution(model_name)
    return loads_from_distribution(ks, p, svc, rho, c, k, n_exp, strict)
