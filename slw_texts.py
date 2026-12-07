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

**Quellen** (je Eintrag Titel, Fundstelle und Lesestufe: Volltext, Teile gelesen, nur Abstract oder nur Sekundärquelle; Feldzahlen aus diesen Quellen stehen hier nicht):

* **Shunko, Niederhoff und Rosokha (2018):** „Humans Are Not Machines: The Behavioral Impact of Queueing Design on Service Time“, Management Science 64(1):453–473, doi 10.1287/mnsc.2016.2610. Lesestufe der Originalarbeit: nur Abstract und zwei Presseberichte. Die Replikation der ersten Hypothese (kürzere Bedienzeiten bei parallelen als bei einer gemeinsamen Schlange, bei sichtbaren Schlangen und fester Bezahlung): Long und Tong (Primärteam) sowie Davis und Flicker (Sekundärteam), „Replication Report for ‚Humans Are Not Machines‘“, 5 Seiten, Management-Science-Replikationsreihe der Universität Texas Dallas, dazu die Antwort der Originalautoren vom 11.06.2022 (3 Seiten); Lesestufe: Bericht und Antwort im Volltext. Ergebnis: Im Original p = 0,027 bei 113 Teilnehmenden in den beiden verglichenen Bedingungen; in den zwei Replikationen (246 und 252 Teilnehmende in der Analyse) p = 0,444 und p = 0,430, also kein signifikanter Unterschied, in der zweiten Replikation sogar mit umgekehrter Richtung. Die Originalautoren halten ihr Ergebnis aufrecht und vermuten, dass die höhere Last in der Replikation und veränderte Teilnehmerpools eine Rolle spielen; das ist eine Vermutung, keine Prüfung. Laboraufgabe mit simulierter Kundschaft: nichts über Berufskassierende und nichts über die Wartezeit der Kundschaft.
* **Wang und Zhou (2018):** „Impact of Queue Configuration on Service Time: Evidence from a Supermarket“, Management Science 64(7):3055–3075, doi 10.1287/mnsc.2017.2781. Lesestufe: nur Abstract; Land, Zeitraum und Zahl der Kassierenden des einen Supermarkts nicht geprüft.
* **Rothkopf und Rech (1987):** „Perspectives on Queues: Combining Queues Is Not Always Beneficial“, Operations Research 35(6):906–909, doi 10.1287/opre.35.6.906. Lesestufe: nur Abstract.
* **Whitt (1986):** „Deciding Which Queue to Join: Some Counterexamples“, Operations Research 34(1):55–62, doi 10.1287/opre.34.1.55. Lesestufe: nur Abstract; welche Bedienzeitverteilungen die Gegenbeispiele sind, steht dort nicht und wurde nicht gelesen. Zugleich die Fundstelle für Join-the-Shortest-Queue: Der Abstract nennt als bekanntes Ergebnis (Winston 1977, Weber 1978), dass der Beitritt zur kürzesten Schlange die erwartete Verzögerung bei exponentieller oder nichtfallender Ausfallrate der Bedienzeit minimiert; zu Weber ist nur die Fundstelle Journal of Applied Probability 15:406–413 bekannt (nur Suchtreffer, Titel und Inhalt nicht gelesen), zu Winston keine.
* **Hassin und Haviv (2003):** „To Queue or not to Queue“, Kluwer/Springer, International Series in Operations Research & Management Science 59, ISBN 978-1-4020-7203-1, doi 10.1007/978-1-4615-0359-0. Lesestufe: Teile gelesen (Kapitel 2 Abschnitt 1, S. 21 bis 24, und Abschnitt 10, S. 42 f.; Kapitel 5 Abschnitt 3 zum Wechseln, S. 117 bis 119; Fassung auf der Seite der Autoren). Das Buch behandelt das Wechseln (Jockeying) theoretisch und enthält dazu keine Messungen.
* **Naor (1969):** „The Regulation of Queue Size by Levying Tolls“, Econometrica 37(1):15–24. Lesestufe: Abstract und die Darstellung bei Hassin und Haviv (Kapitel 2 Abschnitt 1, S. 21 bis 24); die Originalarbeit nicht gelesen. Gegenstand ist, ob jemand sich anstellt oder geht; das ist hier nicht modelliert (Abwanderung steht unter „Nicht modelliert“).
* **Disney (1970):** Titel und Fundstelle nicht geprüft. Belegt ist nur, dass der Überblick von Kiggundu, Han, Krummacker und Schotten, „Chronicles of Jockeying in Queueing Systems“, arXiv 2402.11061 (Fassung v5), unter diesem Namen ein M/M/c-Modell mit Wechselschwelle 2 und geschlossener Lösung nennt. Lesestufe: nur Sekundärquelle.
* **Kwak (2017):** „Analysis on the effect of express checkouts in retail stores“, Journal of Applied Business Research 33(4):765–772, doi 10.19030/jabr.v33i4.9998. Lesestufe: nur Abstract (Katalogeintrag); er nennt keine Zahlen und keine Artikelgrenze.
* **Erlang C, Pollaczek-Chintschin, Kiefer-Wolfowitz:** Fundstelle nicht geprüft. Die Formeln und die Zuweisung der gemeinsamen Schlange gelten hier als Lehrbuchwissen; die Demo prüft sie an unabhängigen Rechenwegen und Läufen (Tests), nicht an einer Quelle.

Keine Aussage dieser Demo beruht auf diesen Quellen; Zahlen aus ihnen werden hier nur berichtet, nicht verwendet.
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
