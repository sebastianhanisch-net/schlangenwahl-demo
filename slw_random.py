"""Zufallsströme der Demo: SplitMix64 (`slw_rng.py`, unverändert aus der Vorlage) plus ein schneller, plattformfester Logarithmus.

Warum ein zweiter Logarithmus: `slw_rng.exact_log` rechnet mit `decimal` (45 Stellen) und kostet rund 50 µs je Aufruf; die vorgerechnete Studie braucht
einige Millionen Exponentialzahlen. `fast_log` benutzt nur `math.frexp` (exakt), Addition, Multiplikation und Division: das sind auf jeder Plattform
IEEE-754-Operationen mit demselben Ergebnis, also bitgleiche Folgen unter Windows und Linux. Genauigkeit rund 1e-15 relativ (`tests/test_oracle_random.py`
prüft sie gegen `exact_log` und gegen die Verteilung). Die Normalzahlen kommen aus dem Polarverfahren von Marsaglia (nur Logarithmus, Wurzel und Grundrechenarten,
kein Kosinus)."""

import math

from slw_rng import SplitMix64

_SQRT_HALF = 0.7071067811865476
_LN2 = 0.6931471805599453
# Koeffizienten 1/(2k+1) der Reihe ln m = 2 s (1 + s²/3 + s⁴/5 + …), s = (m − 1)/(m + 1); für |s| ≤ 0,1716 genügen elf Glieder (Rest unter 1e-17)
_COEF = tuple(1.0 / (2 * k + 1) for k in range(11))


def fast_log(x: float) -> float:
    """Natürlicher Logarithmus für x > 0 (nur exakt gerundete Grundoperationen, deshalb auf jeder Plattform bitgleich)."""
    m, e = math.frexp(x)  # x = m · 2^e mit 0,5 ≤ m < 1
    if m < _SQRT_HALF:
        m *= 2.0
        e -= 1
    s = (m - 1.0) / (m + 1.0)
    z = s * s
    acc = _COEF[10]
    for k in range(9, -1, -1):
        acc = acc * z + _COEF[k]
    return e * _LN2 + 2.0 * s * acc


class Stream(SplitMix64):
    """SplitMix64 mit `expo` (Inversionsverfahren über `fast_log`) und `normal` (Polarverfahren)."""

    def __init__(self, seed: int):
        super().__init__(seed)
        self._spare = None

    def expo(self, mean: float) -> float:
        return -mean * fast_log(1.0 - self.random())

    def normal(self) -> float:
        if self._spare is not None:
            z, self._spare = self._spare, None
            return z
        while True:
            u = 2.0 * self.random() - 1.0
            v = 2.0 * self.random() - 1.0
            s = u * u + v * v
            if 0.0 < s < 1.0:
                break
        f = math.sqrt(-2.0 * fast_log(s) / s)
        self._spare = v * f
        return u * f
