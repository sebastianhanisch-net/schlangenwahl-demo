"""Kleine Statistik für gepaarte Läufe: Mittel, Standardfehler (aus den Läufen), Differenz und Verhältnis der Mittel. Reines Python."""

import math


def mean(x) -> float:
    x = list(x)
    return math.fsum(x) / len(x)


def sd(x) -> float:
    x = list(x)
    m = mean(x)
    return math.sqrt(math.fsum((v - m) ** 2 for v in x) / (len(x) - 1)) if len(x) > 1 else float("nan")


def se(x) -> float:
    """Standardfehler des Mittels aus den Läufen: Standardabweichung der Lauf-Mittel durch √R."""
    x = list(x)
    return sd(x) / math.sqrt(len(x)) if len(x) > 1 else float("nan")


def diff_mean_se(a, b) -> tuple[float, float]:
    """Gepaarte Differenz a − b über die Läufe: (Mittel, Standardfehler)."""
    d = [x - y for x, y in zip(a, b)]
    return mean(d), se(d)


def ratio_mean_se(a, b) -> tuple[float, float]:
    """Verhältnis der Mittel mean(a)/mean(b) und sein Standardfehler (Delta-Methode mit der Kovarianz der gepaarten Läufe). Das Verhältnis der Mittel,
    nicht das Mittel der Verhältnisse."""
    a, b = list(a), list(b)
    r = len(a)
    ma, mb = mean(a), mean(b)
    if mb == 0.0 or r < 2:
        return float("nan"), float("nan")
    ratio = ma / mb
    va = sum((x - ma) ** 2 for x in a) / (r - 1)
    vb = sum((y - mb) ** 2 for y in b) / (r - 1)
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (r - 1)
    var = (va - 2.0 * ratio * cov + ratio * ratio * vb) / (mb * mb * r)
    return ratio, math.sqrt(max(var, 0.0))


def quantile(x, p: float) -> float:
    """Empirisches p-Quantil nach der Regel „kleinster Wert, unter dem mindestens der Anteil p liegt“ (nearest rank): Element ⌈p·n⌉ der sortierten Werte."""
    s = sorted(x)
    k = max(1, math.ceil(p * len(s)))
    return s[k - 1]


def verdict_of_diff(d: float, s: float, z: float = 3.0) -> str:
    """Gepaarte Differenz „A minus B“: „besser“ (A kleiner, über z Standardfehler), „schlechter“ (A größer) oder „gleich“ (nicht zu unterscheiden)."""
    if s != s or abs(d) <= z * s:
        return "gleich"
    return "besser" if d < 0 else "schlechter"
