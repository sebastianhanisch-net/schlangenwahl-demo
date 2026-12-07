"""Texte, die App und README wörtlich teilen (ein Test sucht den App-Text in der README): „Annahmen, Grenzen und bekannte Probleme“.

Die Parameter stehen als Konstanten in `slw_constants.py`; alle Zahlen dieses Textes sind diese Parameter oder die Zahl der Läufe der Studie (`slw_study.RUNS`), keine Messwerte."""

import slw_constants as C
from slw_study import RUNS

_M10, _S10 = C.BASKET_PARAMS["ln10"]
_M15, _S15 = C.BASKET_PARAMS["ln15"]


def _de(x: float) -> str:
    return f"{x:g}".replace(".", ",")


ASSUMPTIONS_MARKDOWN = f"""
**Annahmen (alles erfunden, keine Handelsdaten, keine Zahl „typisch für Supermärkte“):**

* Eine Filiale mit c gleichen Kassen, je Kasse eine Schlange nach dem Prinzip „wer zuerst kommt, wird zuerst bedient“ (FIFO). Poisson-Ankünfte; die Last je Kasse ρ ist Ankunftsrate mal mittlere Bedienzeit durch c.
* Bedienzeit: exponentiell mit Mittel {_de(C.EXP_MEAN_S)} s, oder Warenkorb: Artikelzahl lognormal (gerundet, 1 bis {C.BASKET_CAP}; „ln10“: Median {_de(_M10)}, Streuung {_de(_S10)}; „ln15“: Median {_de(_M15)}, Streuung {_de(_S15)}), Bedienzeit = {_de(C.BASKET_S0)} s + {_de(C.BASKET_S1)} s je Artikel. Alle Parameter sind Annahmen und nicht gelesen oder gemessen.
* Zähleinheit ist die **Wartezeit** (Ankunft bis Bedienbeginn, in Sekunden). Die ersten {round(100 * C.BURN_FRACTION)} % der Kunden jedes Laufs zählen nicht (Einschwingzeit). Alle Regeln eines Laufs sehen dieselben Ankünfte und Wagen (gepaarter Vergleich).
* Die Kundschaft wählt einmal beim Anstellen; wer wechselt, verliert seinen Platz. Der Schätzfehler σ der Restarbeit und der Anteil q der aufmerksamen Kundschaft sind **Modellparameter**, kein Befund über Menschen.
* „Langsamere Bediener“ steht für Selbstbedienungskassen nur als Annahme: alle Kundschaft benutzt sie, gleiche Zahl von Stationen, Bedienzeit mal Faktor f. Ob Selbstbedienung die Wartezeit im Feld senkt oder erhöht, sagt diese Demo nicht.

**Grenzen:**

* Nicht modelliert: Abwanderung (Balking), Wechselkosten, eigenes Tempo oder Verhalten der Kundschaft, nichtstationäre Ankünfte und Schübe, Personalplanung und Kosten, mehr als eine Kassenart, gemischte Nutzung von Selbstbedienung.
* Die Studie hat {RUNS} gepaarte Läufe je Zelle; Standardfehler aus so wenigen Läufen sind grobe Spannen. „Nicht zu unterscheiden“ heißt: Differenz höchstens 3 Standardfehler. Das ist eine Festlegung der Demo, ohne Fehlerniveau, ohne Annahme über die Verteilung des Standardfehlers und ohne Korrektur für die vielen Vergleiche.
* Nicht gemessen: Express-Spur bei 50 und 200 Kassen und bei Last 95 %; Wechseln bei 200 Kassen; Warenkorb „ln15“ bei 200 Kassen; Schätzfehler bei exponentieller Bedienzeit und bei anderer Last als 90 %; Abstimmung der Express-Spur nur auf dem Raster der Studie (Grenze k und Zahl der Express-Kassen).
* Die Kassenzahlen 50 und 200 sind keine Filialgrößen, sie stehen für die Vergleichbarkeit mit `power-of-d-demo`.

**Bekannte Probleme und Unsicherheiten:**

* Dass **Wechseln** im Mittel die Wartezeit der gemeinsamen Schlange wiederherstellt, folgt aus einer eigenen Herleitung über die Arbeitserhaltung (keine freie Kasse, solange irgendwo jemand wartet; nicht bewiesen und keine Literaturaussage). Die Demo **misst** es an den Zellen der Studie; je Kunde gilt es nicht (Handbeispiel), und das 95-%-Quantil der Wartezeit kann höher liegen als in der gemeinsamen Schlange.
* Dass die Wahl nach Restarbeit lauf-für-Lauf die gemeinsame Schlange ist, ist Lehrbuchwissen und wird hier an Läufen geprüft (Test, nur für c = 1, 2, 3 und 5), nicht neu bewiesen. Die **Deutung** der Mehrwartezeit durch fehlende Arbeitserhaltung ist eine Deutung der Messung.
* Die Zählungen („in 15 von 21 Zellen besser“ und ähnliche) hängen an diesen Läufen und an der Grenze von 3 Standardfehlern; zwei Zellen der Artikelzahl liegen nahe an dieser Grenze (README, Befund zur Artikelzahl).
* Warum die Artikelregel bei wenigen Kassen und hoher Last schlechter ist als „nur Köpfe“, ist eine **Deutung** (der Bediente wird voll gezählt, die Artikelsumme sagt wenig über die Restzeit), nicht gemessen.
* Bei exponentieller Bedienzeit ist die Artikelzahl ein Platzhalter: „Artikelregel gleich nur Köpfe“ ist dort eine Festlegung der Demo, keine Messung.
* „Bessere Alternative im Rückblick“ rechnet mit bekannten Bedienzeiten der Wartenden; „Überholt“ ist schon in der gemeinsamen Schlange hoch und wird hier nicht als Maß für schlechte Wahl gezeigt.
* Verhältnisse bei sehr kleinen Wartezeiten (viele Kassen, Last 80 %) hängen an Bruchteilen von Sekunden; die Tabelle kennzeichnet, wenn das Verhältnis nicht stabil messbar ist.
* Zufall kommt aus SplitMix64 mit eigenem Logarithmus (kein Bibliothekslogarithmus), damit gleiche Zufalls-Seeds dieselben Folgen liefern; die Neu-Rechnen-Tests der Suite vergleichen deshalb nur in einem engen Band.

**Quellen (Lesestufe: Kurzfassung, Lehrbuch oder Überblick; keine im Volltext gelesen, Feldzahlen daraus stehen hier nicht):** Hassin und Haviv (2003, Lehrbuch „To Queue or not to Queue“), Abschnitt zum Wechseln (Jockeying); Disney (1970) nur über einen Überblick; Whitt (1986, Operations Research 34(1)) und Rothkopf und Rech (1987, Operations Research 35(6)) nur als Kurzfassung; Wang und Zhou (2018, Management Science 64(7)) nur als Kurzfassung; Shunko, Niederhoff und Rosokha (2018) mit zwei Replikationen, die den Befund nicht bestätigten; Kwak (2017) zur Express-Spur nur als Kurzfassung. Keine Aussage dieser Demo beruht auf diesen Quellen; bei Whitt wird nichts über den Inhalt behauptet, das über die Kurzfassung hinausgeht.
""".strip()


RAND_MARKDOWN = (
    f"Offen nach unten und oben: K = 1 nimmt alles unterhalb von {_de(1.5)}, P(K = 1) = Φ((ln {_de(1.5)} − μ)/s), und K = {C.BASKET_CAP} nimmt alles "
    f"oberhalb von {_de(C.BASKET_CAP - 0.5)}, P(K = {C.BASKET_CAP}) = 1 − Φ((ln {_de(C.BASKET_CAP - 0.5)} − μ)/s). Damit summieren sich die Wahrscheinlichkeiten schon auf 1; "
    "der Code normiert zusätzlich, was nur Rundungsfehler ausgleicht (Abweichung unter 1e-12, Test)."
)

SYMBOLE_MARKDOWN = (
    "**Hinweis zu den Symbolen** (einige Buchstaben haben mehrere Bedeutungen): k ist in der Formel der Bedienzeit ein Wert der Artikelzahl, in Erlang C der Summationsindex und bei der "
    "Express-Kasse die Grenze der Artikelzahl für kleine Wagen; s ist die Streuung (Standardabweichung) der Logarithmen der Artikelzahl, ohne Einheit und nicht die Sekunde, S die Bedienzeit; "
    "μ = ln m ist der Mittelwert der Logarithmen der Artikelzahl und keine Bedienrate; cv² ist ein einziges Symbol (quadrierter Variationskoeffizient, englisch squared coefficient of "
    "variation, SCV), nicht c mal v²."
)

BEGRIFFE_MARKDOWN = """
**Begriffe der Demo** (wo es einen Lehrbuchbegriff gibt, steht er in Klammern):

* **Köpfe** („nur Köpfe“): die Zahl der Kunden je Schlange, der Bediente mitgezählt; gewählt wird die Schlange mit der kleinsten Zahl (in der Literatur Join-the-Shortest-Queue, JSQ).
* **Last je Kasse** ρ (Auslastung, englisch utilization): Ankunftsrate mal mittlere Bedienzeit, geteilt durch die Zahl der Kassen.
* **Zufall** (zufällige Zuteilung, englisch random routing): jede Kasse gleich wahrscheinlich, ohne jede Information; nur als exakte Referenz gerechnet.
* **Restarbeit** (englisch workload): die verbleibende Bedienzeit aller Kunden einer Schlange, beim Bedienten nur der Rest; die Wahl der kleinsten Restarbeit heißt in der Literatur Least Work Left.
* **Gemeinsame Schlange** (englisch pooling): eine Schlange für alle Kassen; wer an der Reihe ist, geht zu der Kasse, die zuerst frei wird.
* **Wechseln** (englisch jockeying): wer sich angestellt hat, darf die Schlange wechseln. **Express-Kasse** (englisch express lane): eine Kasse für kleine Wagen.
* **Vorfahrt** (Prioritätsregel, englisch priority rule): eine gemeinsame Schlange, in der wartende Kleine vor Großen bedient werden (nicht unterbrechend, innerhalb der Gruppe in Ankunftsreihenfolge).
* **Lücke**: der Unterschied der mittleren Wartezeit zwischen „nur Köpfe“ und der gemeinsamen Schlange. „Anteil der Lücke, den eine Regel schließt“ ist die Wartezeit von „nur Köpfe“ minus die Wartezeit der Regel, geteilt durch die Lücke.
* **Kipp-Faktor** f\\* (ein Begriff der Demo, kein Lehrbuchbegriff): der Faktor auf die mittlere Bedienzeit, bei dem die gemeinsame Schlange mit der längeren Bedienzeit (gleiche Ankunftsrate, also höhere Last) so lange wartet wie eine Referenz mit der ursprünglichen Bedienzeit; die Referenz ist die Zufallszuteilung oder „nur Köpfe“.
* **Zähleinheit**: die gezählte Größe, hier die Wartezeit in Sekunden von der Ankunft bis zum Bedienbeginn; die Bedienzeit zählt nicht mit.
* **Zelle**: eine feste Kombination aus Bedienzeit, Kassenzahl und Last, gerechnet in zehn gepaarten Läufen. **Leiter**: die Reihe der Sichten „nur Köpfe“, Artikelzahl, Restarbeit mit Schätzfehler und Restarbeit.
* **Einschwingzeit** (englisch warm-up): die ersten 10 % der Kunden jedes Laufs, die nicht zählen. **Gepaarte Läufe** (englisch common random numbers): alle Regeln eines Laufs sehen dieselben Ankünfte und Wagen.
""".strip()
