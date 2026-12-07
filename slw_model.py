"""Bedienzeitmodelle: exponentiell und Warenkorb (Artikelzahl lognormal, gerundet). Alles erfunden, keine Handelsdaten.

Warenkorb: Artikelzahl = auf ganze Zahlen gerundete lognormale Größe (Median `median`, Streuung `sigma` der Logarithmen), auf 1 bis 200 begrenzt;
Bedienzeit = 20 s + 3 s je Artikel. Die Wahrscheinlichkeitsfunktion wird mit `decimal` gerechnet (Fehlerfunktion als Reihe, Logarithmus aus `slw_rng`), damit
sie auf jeder Plattform dieselben Bits hat; gezogen wird per Inversion mit einer Gleichverteilten (`bisect`)."""

import bisect
import decimal
import functools
import math
from dataclasses import dataclass

import slw_constants as C
from slw_rng import exact_log
from slw_random import Stream

_CTX = decimal.Context(prec=45)
_PI = decimal.Decimal("3.14159265358979323846264338327950288419716939937510")  # lint-ok: dezimalpunkt (Zahl im Quelltext, keine Anzeige)
_SQRT_PI = _CTX.sqrt(_PI)
_SQRT2 = _CTX.sqrt(decimal.Decimal(2))


def _erf(x: decimal.Decimal) -> decimal.Decimal:
    """Fehlerfunktion als Potenzreihe, 2/√π · Σ (−1)ⁿ x^(2n+1) / (n! (2n+1)); für |x| ≥ 6 gleich ±1 (Abstand unter 1e-16)."""
    if x >= 6:
        return decimal.Decimal(1)
    if x <= -6:
        return decimal.Decimal(-1)
    x2 = _CTX.multiply(x, x)
    term = x          # x^(2n+1) / n!
    total = x
    n = 0
    limit = decimal.Decimal(10) ** -46
    while True:
        n += 1
        term = _CTX.divide(_CTX.multiply(term, -x2), n)
        add = _CTX.divide(term, 2 * n + 1)
        total = _CTX.add(total, add)
        if abs(add) < limit:
            break
    return _CTX.divide(_CTX.multiply(decimal.Decimal(2), total), _SQRT_PI)


def _phi(z: decimal.Decimal) -> decimal.Decimal:
    """Verteilungsfunktion der Standardnormalverteilung."""
    return _CTX.divide(_CTX.add(decimal.Decimal(1), _erf(_CTX.divide(z, _SQRT2))), decimal.Decimal(2))


@functools.lru_cache(maxsize=None)
def basket_pmf(median: float, sigma: float, cap: int = C.BASKET_CAP) -> tuple[tuple[int, ...], tuple[float, ...]]:
    """Wahrscheinlichkeitsfunktion der Artikelzahl 1..cap: P(k) = Φ((ln(k+½) − μ)/σ) − Φ((ln(k−½) − μ)/σ), unten und oben offen, normiert."""
    mu = exact_log(float(median))
    dmu, dsig = decimal.Decimal(mu), decimal.Decimal(float(sigma))
    probs = []
    for k in range(1, cap + 1):
        lo = decimal.Decimal(0) if k == 1 else _phi(_CTX.divide(_CTX.subtract(decimal.Decimal(exact_log(k - 0.5)), dmu), dsig))
        hi = decimal.Decimal(1) if k == cap else _phi(_CTX.divide(_CTX.subtract(decimal.Decimal(exact_log(k + 0.5)), dmu), dsig))
        probs.append(float(_CTX.subtract(hi, lo)))
    total = math.fsum(probs)
    return tuple(range(1, cap + 1)), tuple(p / total for p in probs)


@dataclass(frozen=True)
class Model:
    """Bedienzeitmodell. `name`: „exp“, „ln10“ oder „ln15“."""

    name: str
    label: str
    mean_s: float            # mittlere Bedienzeit in Sekunden
    cv2: float               # quadrierter Variationskoeffizient der Bedienzeit
    has_items: bool          # False: die Artikelzahl ist ein Platzhalter (immer 1) und sagt nichts über die Bedienzeit
    mean_items: float | None

    def draw(self, rng: Stream) -> tuple[int, float]:
        """Eine Ziehung (Artikelzahl, Bedienzeit in s)."""
        if not self.has_items:
            return 1, rng.expo(self.mean_s)
        _, cum = _tables(self.name)
        idx = bisect.bisect_right(cum, rng.random())
        if idx >= len(cum):
            idx = len(cum) - 1
        k = idx + 1
        return k, C.BASKET_S0 + C.BASKET_S1 * k

    def service_of_items(self, k: int) -> float:
        return C.BASKET_S0 + C.BASKET_S1 * k


@functools.lru_cache(maxsize=None)
def _tables(name: str):
    median, sigma = C.BASKET_PARAMS[name]
    ks, p = basket_pmf(median, sigma)
    cum = []
    acc = 0.0
    for x in p:
        acc += x
        cum.append(acc)
    return p, tuple(cum)


@functools.lru_cache(maxsize=None)
def get_model(name: str) -> Model:
    if name == "exp":
        return Model("exp", C.MODEL_LABELS["exp"], C.EXP_MEAN_S, 1.0, False, None)
    if name in C.BASKET_PARAMS:
        median, sigma = C.BASKET_PARAMS[name]
        ks, p = basket_pmf(median, sigma)
        svc = [C.BASKET_S0 + C.BASKET_S1 * k for k in ks]
        m1 = math.fsum(s * q for s, q in zip(svc, p))
        m2 = math.fsum(s * s * q for s, q in zip(svc, p))
        mean_items = math.fsum(k * q for k, q in zip(ks, p))
        return Model(name, C.MODEL_LABELS[name], m1, m2 / (m1 * m1) - 1.0, True, mean_items)
    raise ValueError(f"unbekanntes Modell: {name}")


def basket_distribution(name: str):
    """(Artikelzahlen, Wahrscheinlichkeiten, Bedienzeiten) des Warenkorbmodells, für exakte Rechnungen (Express-Last)."""
    median, sigma = C.BASKET_PARAMS[name]
    ks, p = basket_pmf(median, sigma)
    return ks, p, tuple(C.BASKET_S0 + C.BASKET_S1 * k for k in ks)


@dataclass
class Inputs:
    """Gemeinsame Zufallszahlen eines Laufs: alle Regeln sehen dieselben Ankünfte und Warenkörbe (gepaart)."""

    arr: list[float]
    items: list[int]
    svc: list[float]
    u: list[float]      # Gleichstände
    uf: list[float]     # Aufmerksamkeit (Wechseln: aufmerksam, wenn uf < q)


def make_inputs(model: Model, rho: float, c: int, n: int, seed: int) -> Inputs:
    """n Kunden: Poisson-Ankünfte mit Rate λ = ρ·c/E[S] (je Sekunde), Warenkorb bzw. Bedienzeit, je Kunde zwei Gleichverteilte (Gleichstand, Aufmerksamkeit).
    Reihenfolge der Ziehungen je Kunde: Zwischenankunftszeit, Warenkorb (bzw. Bedienzeit), Gleichstand, Aufmerksamkeit."""
    rng = Stream(seed)
    mean_gap = model.mean_s / (rho * c)
    arr, items, svc, u, uf = [], [], [], [], []
    t = 0.0
    for _ in range(n):
        t += rng.expo(mean_gap)
        k, s = model.draw(rng)
        arr.append(t)
        items.append(k)
        svc.append(s)
        u.append(rng.random())
        uf.append(rng.random())
    return Inputs(arr, items, svc, u, uf)
