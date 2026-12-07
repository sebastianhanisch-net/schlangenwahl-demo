# Welche Kasse, wenn man nur die Köpfe sieht? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-schlangenwahl-demo.streamlit.app/)**

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`). **Anwendungsbeispiel, keine Beratung: alle Zahlen sind erfundene Modellannahmen, keine Handelsdaten.** Eine erfundene Filiale hat c gleiche Kassen, je Kasse eine Schlange (FIFO). Die Kundschaft stellt sich einmal an und sieht dabei nur die **Köpfe** (Zahl der Kunden je Schlange), die **Artikel** in den Wagen oder die **Restarbeit** (verbleibende Bedienzeit je Schlange, der Idealfall). Die Demo misst, was die fehlende Information an Wartezeit kostet, ob **Wechseln** sie ersetzt und was eine **Express-Kasse** bewirkt. Drei Reiter, je ein Experiment mit Verdikt: „1 · Wer sieht was?“, „2 · Wechseln“, „3 · Express-Spur“. Kleine Filialen (c bis 12) werden live gerechnet; die Größen c = 4, 10, 50 und 200 sind vorgerechnet (50 und 200 Kassen stehen für die Vergleichbarkeit mit `power-of-d-demo`, es sind keine Filialgrößen).

## Warum dieses Problem

Du siehst vier Köpfe und einen Wagen mit 50 Artikeln: welche Schlange? In diesem Modell braucht der Wagen mit 50 Artikeln 170 s (20 s + 3 s je Artikel), vier Wagen mit je 5 Artikeln zusammen 140 s: Wer nur zählt, wie viele Kunden anstehen, sieht das nicht. Die Frage der Demo: **Wie viel Wartezeit kostet es, nur die Köpfe zu sehen, statt die Restarbeit; und welche Teile dieser Information lassen sich mit Artikelzahl, Wechseln oder einer Express-Kasse zurückholen?** Dass die Wahl nach Köpfen in getrennten Schlangen schlechter wartet als eine gemeinsame Schlange, ist bei exponentieller Bedienzeit aus `power-of-d-demo` und `mmc-queue-demo` bekannt; neu ist hier die Bedienzeit mit Warenkorb (Artikelzahl, ungleiche Wagen), die Stufenleiter der Information, das Wechseln und die Express-Kasse. Das Ergebnis ist ein Befund über **Information**, nicht über das Getrenntsein der Schlangen: Wer die Restarbeit sieht, wartet in diesem Modell exakt wie in einer gemeinsamen Schlange.

## Messweise und Abgrenzung

Jede Messzahl dieser README stammt aus der eigenen Studie (`slw_study.json`, Erzeuger `slw_study.py`, **zehn gepaarte Läufe je Zelle**, Standardfehler aus den Läufen) oder ist exakt gerechnet; Ausnahmen (Zahlen aus `power-of-d-demo`, Testzahlen) sind im Text gekennzeichnet. Zahlen aus früheren Vormessungen mit vier bis sechs Läufen je Zelle sind nicht übernommen (Abweichungen: `BAUSTAND.md`). Zur Abgrenzung:

* Die Standardfehler stehen bei jeder Zahl, bei der sie für die Aussage zählen.
* Ein Reiter „Bedienertempo“ gibt es nicht; eine Zeile unter Reiter 1 nennt den Befund zu langsameren Bedienern und verweist auf `power-of-d-demo`.
* Die Aussage „Artikelzahl hilft“ gilt nur mit Kassenzahl und Last: Bei wenigen Kassen und hoher Last ist sie schlechter als „nur Köpfe“ (siehe Befunde).
* Die Nachrechnung der Verhältnisse von `power-of-d-demo` („nur Köpfe“ gegen gemeinsame Schlange) wird mit den dortigen Zahlen nebeneinandergestellt, ohne „stimmt“ oder „weicht ab“ zu urteilen: die dortigen Zahlen haben keine Standardfehler je Zelle (siehe Befunde).

## Modell

* c gleiche Kassen, je Kasse eine FIFO-Schlange oder eine gemeinsame Schlange; Poisson-Ankünfte; Last je Kasse ρ = λ·E[S]/c mit der Ankunftsrate λ und der mittleren Bedienzeit E[S].
* **Bedienzeit:** exponentiell (Mittel 60 s) oder Warenkorb: Artikelzahl lognormal, gerundet, 1 bis 200; Bedienzeit = 20 s + 3 s je Artikel. „ln10“ (Median 8, Streuung 1,0): Mittel 59,4 s, Variationskoeffizient² 0,70, im Mittel 13,1 Artikel. „ln15“ (Median 5, Streuung 1,5, schwerer Tail): Mittel 62,8 s, Variationskoeffizient² 1,69, im Mittel 14,3 Artikel. Die Zahlen sind aus der Verteilung gerechnet.
* **Warenkorbverteilung, Ränder:** Offen nach unten und oben: K = 1 nimmt alles unterhalb von 1,5, P(K = 1) = Φ((ln 1,5 − μ)/s), und K = 200 nimmt alles oberhalb von 199,5, P(K = 200) = 1 − Φ((ln 199,5 − μ)/s). Damit summieren sich die Wahrscheinlichkeiten schon auf 1; der Code normiert zusätzlich, was nur Rundungsfehler ausgleicht (Abweichung unter 1e-12, Test).
* **Regeln der Kundschaft:** *Zufall* (nur als exakte Referenz), *nur Köpfe* (kürzeste Schlange nach Kundenzahl, der Bediente mitgezählt, Gleichstand zufällig), *Artikelzahl* (kleinste Artikelsumme, der Bediente voll gezählt), *Restarbeit mit Schätzfehler σ* (wahre Restarbeit mal exp(σ·Z), Z standardnormal; σ = 0,5 heißt Faktor 1,65 je Standardabweichung, σ = 4 Faktor 55), *Restarbeit* (σ = 0, **gleich der gemeinsamen Schlange**), *Wechseln* (Wahl nach Köpfen, danach wechselt, solange die längste Schlange mindestens zwei Kunden mehr hat als die kürzeste, der letzte wartende aufmerksame Kunde der längsten ans Ende der kürzesten; Anteil q aufmerksam), *Express* (strikt oder frei) und *Vorfahrt* (gemeinsame Schlange, wartende Kleine zuerst).
* **Zähleinheit:** Wartezeit = Ankunft bis Bedienbeginn in Sekunden (die Bedienzeit zählt nicht mit). Die ersten 10 % der Kunden jedes Laufs zählen nicht (Einschwingzeit). „Bessere Alternative im Rückblick“ ist der Anteil der Kundschaft, deren Wartezeit größer war als in der besten anderen Schlange zum Ankunftszeitpunkt.
* Formeln (Erlang C, Pollaczek-Chintschin, Restarbeit, Last der Express-Kasse, Kipp-Faktor) stehen im 📐-Expander der App.

**Hinweis zu den Symbolen** (einige Buchstaben haben mehrere Bedeutungen): k ist in der Formel der Bedienzeit ein Wert der Artikelzahl, in Erlang C der Summationsindex und bei der Express-Kasse die Grenze der Artikelzahl für kleine Wagen; s ist die Streuung (Standardabweichung) der Logarithmen der Artikelzahl, ohne Einheit und nicht die Sekunde, S die Bedienzeit; μ = ln m ist der Mittelwert der Logarithmen der Artikelzahl und keine Bedienrate; cv² ist ein einziges Symbol (quadrierter Variationskoeffizient, englisch squared coefficient of variation, SCV), nicht c mal v².

**Begriffe der Demo** (wo es einen Lehrbuchbegriff gibt, steht er in Klammern):

* **Köpfe** („nur Köpfe“): die Zahl der Kunden je Schlange, der Bediente mitgezählt; gewählt wird die Schlange mit der kleinsten Zahl (in der Literatur Join-the-Shortest-Queue, JSQ).
* **Last je Kasse** ρ (Auslastung, englisch utilization): Ankunftsrate mal mittlere Bedienzeit, geteilt durch die Zahl der Kassen.
* **Zufall** (zufällige Zuteilung, englisch random routing): jede Kasse gleich wahrscheinlich, ohne jede Information; nur als exakte Referenz gerechnet.
* **Restarbeit** (englisch workload): die verbleibende Bedienzeit aller Kunden einer Schlange, beim Bedienten nur der Rest; die Wahl der kleinsten Restarbeit heißt in der Literatur Least Work Left.
* **Gemeinsame Schlange** (englisch pooling): eine Schlange für alle Kassen; wer an der Reihe ist, geht zu der Kasse, die zuerst frei wird.
* **Wechseln** (englisch jockeying): wer sich angestellt hat, darf die Schlange wechseln. **Express-Kasse** (englisch express lane): eine Kasse für kleine Wagen.
* **Vorfahrt** (Prioritätsregel, englisch priority rule): eine gemeinsame Schlange, in der wartende Kleine vor Großen bedient werden (nicht unterbrechend, innerhalb der Gruppe in Ankunftsreihenfolge).
* **Lücke**: der Unterschied der mittleren Wartezeit zwischen „nur Köpfe“ und der gemeinsamen Schlange. „Anteil der Lücke, den eine Regel schließt“ ist die Wartezeit von „nur Köpfe“ minus die Wartezeit der Regel, geteilt durch die Lücke.
* **Kipp-Faktor** f\* (ein Begriff der Demo, kein Lehrbuchbegriff): der Faktor auf die mittlere Bedienzeit, bei dem die gemeinsame Schlange mit der längeren Bedienzeit (gleiche Ankunftsrate, also höhere Last) so lange wartet wie eine Referenz mit der ursprünglichen Bedienzeit; die Referenz ist die Zufallszuteilung oder „nur Köpfe“.
* **Zähleinheit**: die gezählte Größe, hier die Wartezeit in Sekunden von der Ankunft bis zum Bedienbeginn; die Bedienzeit zählt nicht mit.
* **Zelle**: eine feste Kombination aus Bedienzeit, Kassenzahl und Last, gerechnet in zehn gepaarten Läufen. **Leiter**: die Reihe der Sichten „nur Köpfe“, Artikelzahl, Restarbeit mit Schätzfehler und Restarbeit.
* **Einschwingzeit** (englisch warm-up): die ersten 10 % der Kunden jedes Laufs, die nicht zählen. **Gepaarte Läufe** (englisch common random numbers): alle Regeln eines Laufs sehen dieselben Ankünfte und Wagen.

## Methodik

* **Pfadweise Simulation mit gepaarten Läufen:** Alle Regeln eines Laufs sehen dieselben Ankünfte und Warenkörbe; Differenzen und Standardfehler werden über die Läufe gerechnet (`slw_stats.py`). „Nicht zu unterscheiden“ heißt: Differenz höchstens 3 Standardfehler. Das ist eine **Festlegung der Demo** (`Z_LIMIT` in `slw_evaluation.py`): Es gibt kein Fehlerniveau, keine Annahme über die Verteilung des Standardfehlers (weder Normal- noch t-Verteilung) und keine Korrektur für die vielen Vergleiche (33 Zellen und mehr); die Schwelle ist nicht aus Code oder Messung begründet.
* **Zufall:** SplitMix64 mit eigenem Logarithmus (`slw_rng.py`, unveränderte Vorlage; `slw_random.py`), damit gleiche Zufalls-Seeds dieselben Folgen liefern. Kein numpy in der Simulation.
* **Exakt gerechnet, nicht simuliert:** Erlang C über die Erlang-B-Rekursion (gilt auch für c = 200), Zufallszuteilung (M/M/1 bzw. Pollaczek-Chintschin), Kipp-Faktor durch Bisektion auf Erlang C, Last der strikten Express-Kasse aus der Warenkorbverteilung (`slw_exact.py`).
* **Vorgerechnete Studie** (`slw_study.json`): 33 Zellen der Leiter (Bedienzeit exponentiell, ln10, ln15 mal c = 4, 10, 50, 200 mal Last 80, 90, 95 %; ln15 ohne c = 200), 5 Zellen Schätzfehler (Last 90 %; Tabelle unter den Befunden), 8 Zellen Express (ln10 und ln15, c = 4 und 10, Last 80 und 90 %). Zufalls-Seeds der Messung 1000 bis 1009.
* **Lauflänge** (Kunden je Lauf, davon zählen die ersten 10 % nicht): Leiter 200.000 bei c = 4 und 10, 300.000 bei c = 50 und 200; Schätzfehler 150.000 in allen fünf Zellen; Express 100.000 (Abstimmung 60.000). Ob die Läufe lang genug sind, beurteilt die Demo nur über die Standardfehler der Zellen: Das Verhältnis „nur Köpfe“ gegen gemeinsame Schlange ist in 32 von 33 Zellen der Leiter stabil messbar (Standardfehler höchstens 10 % des Verhältnisses), nur bei ln10, c = 200, Last 80 % nicht. Einen Test auf ausreichende Lauflänge gibt es nicht; ln15 bei c = 200 ist nicht gemessen.
* **Erzeugen und Nachrechnen:** `python slw_study.py --part ladder|noise|express|selfcheck`, Nachrechnen eines Laufs dreier Zellen: `python slw_study.py --check`.
* **Express-Kasse, gleich stark abgestimmt:** „Standard“ (Grenze 10 Artikel, eine Express-Kasse) und „abgestimmt“ (Grenze k aus 3, 5, 10, 15, 20 und 30 sowie Zahl der Express-Kassen, gewählt auf getrennten Zufalls-Seeds 500, 501, 502 mit je 60.000 Kunden; gemessen auf den Seeds der Messung mit je 100.000 Kunden), nur unter Einstellungen, deren Last je Kasse unter 0,97 liegt; frei und strikt; dazu die Vorfahrt als stärkerer Gegner mit mehr Information. Bei der **Vorfahrt** (eine gemeinsame Schlange, keine eigenen Express-Kassen) heißt „Standard“: Grenze 10 Artikel; „abgestimmt“: Grenze k aus demselben Raster, auf denselben getrennten Zufalls-Seeds gewählt. Alle Express- und Vorfahrt-Zeilen vergleichen mit „nur Köpfe“ ohne Express; die gemeinsame Schlange ohne Vorfahrt steht in der App (Reiter 3) als Vergleichswert über der Tabelle, in dieser README nicht.
* **Live-Rechnung** in der App: vier gepaarte Läufe zu je 15.000 Kunden mit sichtbarem Zufalls-Seed; Standardfehler aus vier Läufen sind grobe Spannen.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen: Modell oben, Bedienzeit exponentiell oder Warenkorb, Wartezeit in Sekunden, zehn gepaarte Läufe je Zelle, jeweils mit der Zelle genannt, für die sie gelten. Beleg: `tests/test_claims.py` (jede Zahl, aus der Studie über dieselben Auswertungsfunktionen wie die App neu gerechnet, und ihre Schreibweise in dieser README).

| Frage | Befund |
|---|---|
| Wartet die Wahl nach Restarbeit wie die gemeinsame Schlange? | Ja, **Lauf für Lauf** (geprüft nur für c = 1, 2, 3 und 5; für größere c gibt es keinen Test): in den Tests gleiche Wartezeiten wie die gemeinsame Schlange bis 1e-9 s auf je 25 zufälligen Instanzen mit c = 1, 2, 3 und 5 und gleiche Wartezeiten wie eine zweite Umsetzung mit expliziten Schlangen bis 1e-6 s (`tests/test_oracle_schlangenwahl.py`). Das ist Lehrbuchwissen (die gemeinsame Schlange gibt dem Kunden die früh frei werdende Kasse), hier an Läufen geprüft. |
| Was kostet „nur Köpfe“ gegenüber der gemeinsamen Schlange? | In 33 von 33 Zellen wartet „nur Köpfe“ länger (Differenz über 3 Standardfehler). Verhältnis der Mittel von 1,05 (ln15, c = 4, Last 95 %) bis 8,10 (ln10, c = 200, Last 80 %; dort ist die Wartezeit der gemeinsamen Schlange nur Bruchteile einer Sekunde, das Verhältnis ist nicht stabil messbar). |
| Wächst der Abstand mit der Kassenzahl? | Das **Verhältnis** wächst mit der Kassenzahl (in allen 9 Reihen aus Modell und Last); der absolute Abstand sinkt für c ≥ 10 (von c = 4 auf 10 steigt er in 4 von 9 Reihen leicht, alle bei Last 90 oder 95 %). Bei exponentieller Bedienzeit und Last 90 %, c = 4 / 10 / 50 / 200: Verhältnis 1,14 ± 0,00 / 1,37 ± 0,01 / 2,38 ± 0,04 / 3,97 ± 0,08; Abstand in Sekunden 16,2 / 14,5 / 5,9 / 0,8 s. Anteil der Kundschaft mit besserer Schlange im Rückblick: 45 / 44 / 16 / 2 %. Über alle 33 Zellen liegt dieser Anteil bei 0 bis 59 %. |
| Stimmt die simulierte gemeinsame Schlange mit Erlang C? | Bei exponentieller Bedienzeit liegt sie in 12 von 12 Zellen innerhalb von 3 Standardfehlern beim exakten Wert. |
| Hilft die Artikelzahl gegenüber „nur Köpfe“? | **Nicht überall.** Warenkorb-Zellen (ln10 und ln15, c = 4, 10, 50, 200 ohne ln15 bei c = 200): in 15 von 21 Zellen besser, in 5 schlechter, in 1 bei zehn Läufen nicht zu unterscheiden (eine zweite, unabhängige Prüfsimulation außerhalb der Studie sieht dort eher einen Nachteil der Artikelzahl; „nicht zu unterscheiden“ heißt „nicht erkannt“, nicht „gleich“). **Gegenfälle (schlechter):** ln10, c = 4, Last 90 %: +1,8 ± 0,1 s (Köpfe 105,1 s, Artikelzahl 106,9 s); ln10, c = 4, Last 95 %: +5,6 ± 0,3 s; ln10, c = 10, Last 95 %: +2,6 ± 0,2 s; ln15, c = 4, Last 95 %: +7,4 ± 0,6 s; ln15, c = 10, Last 95 %: +1,2 ± 0,4 s. Nicht zu unterscheiden: ln15, c = 4, Last 90 %: +0,4 ± 0,3 s. **Die Zählung 15 / 5 / 1 hängt an diesen Läufen und an der Grenze von 3 Standardfehlern:** ln15, c = 4, Last 90 % liegt bei 1,7 Standardfehlern (gezählt als nicht zu unterscheiden), ln15, c = 10, Last 95 % bei 3,2 Standardfehlern (gezählt als schlechter); beide Zellen fallen mit anderen Zufalls-Seeds vermutlich anders aus (nicht nachgerechnet). Dass der Bediente voll gezählt wird, ist eine Deutung, keine Messung. |
| Und bei vielen Kassen? | Die Artikelzahl ist in 9 von 9 Zellen mit 50 und 200 Kassen besser und schließt 40 bis 82 % der Lücke zwischen „nur Köpfe“ und der Restarbeit (bei 200 Kassen und Last 80 % ist die ganze Lücke nur 0,015 s). Bei c ≤ 10 und Last 80 % sind es 16 bis 61 %. |
| Wie genau muss die Sicht sein? | Restarbeit mit Schätzfehler σ (Modellannahme, kein Befund über Menschen), Last 90 %, 5 Zellen (Tabelle unter diesen Befunden): σ = 0,5 kostet gegenüber der gemeinsamen Schlange +0,6 bis +1,5 %; σ = 1 kostet +2,9 bis +9,6 %. σ = 1 liegt in allen 5 Zellen unter „nur Köpfe“. **σ = 2 liegt bei ln10 und c = 4 über „nur Köpfe“: 107,0 s gegen 105,2 s** (+1,8 ± 0,2 s; bei ln15 und c = 4 noch darunter (-1,8 ± 0,4 s)). σ = 4 liegt in 4 von 5 Zellen über „nur Köpfe“ (nicht bei c = 50). |
| Reicht Wechseln (alle aufmerksam)? | Im **Mittel** ja: In 27 von 27 Zellen (c = 4, 10, 50; alle Bedienzeiten und Lasten) ist die mittlere Wartezeit von der gemeinsamen Schlange nicht zu unterscheiden; Wechseln schließt 99 bis 102 % der Lücke. Beispiel exponentiell, c = 10, Last 90 %: Köpfe 53,3 s, Wechseln 38,8 s, gemeinsame Schlange 38,8 s, Erlang C 40,1 s. Das ist hier gemessen; die Herleitung (Arbeitserhaltung) ist eigen und nicht bewiesen. **Nicht je Kunde:** im Handbeispiel mit fünf Kunden und zwei Kassen summieren sich die Wartezeiten auf 111 s bei „nur Köpfe“, 81 s in der gemeinsamen Schlange und 103 s beim Wechseln; der Kunde, den es trifft (Kunde 4), wartet 70 s statt 22 s (22 s sind die Wartezeit desselben Kunden in der gemeinsamen Schlange); die Daten stehen im Abschnitt „Handbeispiel“. |
| Was kostet Wechseln bei den langen Wartezeiten? | Das 95-%-Quantil der Wartezeit liegt beim Wechseln in den 24 Zellen, in denen es in der gemeinsamen Schlange über 5 s liegt, zwischen -12 % und +39 % gegen die gemeinsame Schlange (exponentiell, c = 10, Last 90 %: 226 s bei „nur Köpfe“, 150 s in der gemeinsamen Schlange, 179 s beim Wechseln). Es gibt 0,07 bis 0,43 Wechsel je Kunde. |
| Und wenn nur ein Teil der Kundschaft wechselt? | Anteil der Lücke („nur Köpfe“ bis gemeinsame Schlange), den q schließt, über die 9 Zellen je Kassenzahl: q = 50 %: 39 bis 46 % (c = 4), 21 bis 29 % (c = 10), 7 bis 19 % (c = 50); q = 75 %: 65 bis 72 % (c = 4), 46 bis 54 % (c = 10), 18 bis 36 % (c = 50). Exponentiell, Last 90 %: q = 50 % schließt 46 / 28 / 10 %, q = 75 % schließt 72 / 53 / 24 % (c = 4 / 10 / 50). **Bei 50 Kassen hilft Wechseln erst bei sehr hohem Anteil:** q = 75 % schließt 18 bis 36 % der Lücke, q = 100 % (alle aufmerksam) 100 % (gerundet, in allen 9 Zellen); gemessen sind nur q = 25, 50, 75 und 100 %, was dazwischen liegt („fast alle“), ist nicht untersucht (bei 200 Kassen nicht gemessen). |
| Hilft eine Express-Kasse? | **Strikt** (Kleine nur an die Express-Kasse), Standardwerte (Grenze 10 Artikel, eine Express-Kasse): in 8 von 8 Zellen überlastet (Last der Express-Kasse 1,08 bis 3,24); abgestimmt in 8 von 8 Zellen schlechter als „nur Köpfe“ (+7,7 bis +65,4 s). **Frei** (Kleine überall, Große nicht an die Express-Kasse), Standard: 3 besser, 4 schlechter, 1 nicht zu unterscheiden; abgestimmt: 7 besser, 1 nicht zu unterscheiden. Relativ zu „nur Köpfe“ liegt „frei, Standard“ von -12 % bis +11 % und „frei, abgestimmt“ bis -20 % (ln15, c = 4, Last 90 %: Grenze 30 und zwei Express-Kassen), auf dem Raster der Studie. Die Wartezeit **verschiebt** sich: ln10, c = 4, Last 80 %, frei, Standard: Kleine 31,4 s statt 44,4 s, Große 77,3 s statt 44,5 s, alle 49,4 s statt 44,4 s. |
| Und die Vorfahrt für Kleine in einer gemeinsamen Schlange? | Ein anderes System (die Wagengröße muss beim Anstellen bekannt sein; `priority-queue-demo`): in 8 von 8 Zellen besser als „nur Köpfe“, Standard (Grenze 10 Artikel) -62 % bis -38 %, abgestimmt (Grenze aus 3, 5, 10, 15, 20 und 30, auf getrennten Zufalls-Seeds gewählt) -64 % bis -43 % der Wartezeit. Sie steht nur als stärkerer Gegner da, nicht als Express-Kasse. Der Unterschied zu „nur Köpfe“ besteht aus mehreren Teilen (eine gemeinsame Schlange statt getrennter, Vorfahrt nach Wagengröße, bekannte Wagengröße); die Zeile trennt sie nicht. |
| Wie viel langsamer dürfen Bediener sein (Modellannahme „Selbstbedienung“)? | Exponentielle Bedienzeit, Last 90 %, **nur gerechnet** (Erlang C, Bisektion; „kippt“ heißt: die gemeinsame Schlange mit den langsameren Bedienern wartet so lange wie die Referenz mit der ursprünglichen Bedienzeit): Gegen Zufallszuteilung kippt die gemeinsame Schlange, wenn die Bedienrate um 7,4 % (c = 4) bis 9,9 % (c = 200) sinkt (4,9 % (c = 2)); gegen die gemessene Wartezeit von „nur Köpfe“ schon bei 0,8 bis 3,9 % längerer Bedienzeit (alle drei Lasten: 0,1 bis 7,2 %; an der Gesamtzeit gemessen 0,04 bis 4,2 %). Kein Befund über Selbstbedienung im Feld. **Wie die Maße zusammenhängen:** Es ist derselbe Kipp-Faktor f\* auf die Bedienzeit, bei gleicher Ankunftsrate λ (die Last der gemeinsamen Schlange steigt auf f\*·ρ und muss unter 1 bleiben). Der Rückgang der Bedienrate ist 1 − 1/f\*, die längere Bedienzeit f\* − 1; gegen Zufallszuteilung sind 7,4 % bis 9,9 % weniger Bedienrate dasselbe wie 8,0 % (c = 4) bis 11,0 % (c = 200) längere Bedienzeit. Die Referenz ist gegen Zufallszuteilung die exakte M/M/1-Wartezeit je Kasse, gegen „nur Köpfe“ die in der Studie gemessene mittlere Wartezeit (exponentiell, gleiche Kassenzahl und Last). „An der Gesamtzeit gemessen“ heißt: Wartezeit plus Bedienzeit f\*·E[S] der gemeinsamen Schlange gegen Wartezeit plus E[S] bei „nur Köpfe“. |
| Reproduziert die eigene Rechnung die Verhältnisse von `power-of-d-demo`? | Das Muster ist gleich (das Verhältnis wächst mit der Kassenzahl); die Zahlen beider Seiten stehen im Folgenden nebeneinander, ein Urteil „stimmt“ oder „weicht ab“ gibt es nicht. Die eigene Studie gibt bei exponentieller Bedienzeit und Last 90 % für das Verhältnis „nur Köpfe“ gegen gemeinsame Schlange 1,37 ± 0,01 (c = 10), 2,38 ± 0,04 (c = 50) und 3,97 ± 0,08 (c = 200); die README dort nennt 1,34, 2,36 und 4,38 (Mittel aus vier Läufen, ohne Standardfehler je Zelle). Die eigenen Standardfehler stammen aus zehn Läufen und sind selbst grob; wie weit die Unterschiede Streuung sind, lässt sich ohne die dortigen Spannen nicht sagen. |

## Schätzfehler: die fünf Zellen

Restarbeit mit Schätzfehler σ bei Last 90 %, je Zelle zehn gepaarte Läufe zu 150.000 Kunden. Mittlere Wartezeit in Sekunden (± Standardfehler aus den Läufen); bei σ steht in Klammern die gepaarte Differenz zu „nur Köpfe“ in Sekunden (negativ: kürzer als „nur Köpfe“), **fett**: länger als „nur Köpfe“ (über 3 Standardfehler). „Gemeinsame Schlange“ ist die Restarbeit ohne Schätzfehler (σ = 0).

| Zelle (Bedienzeit, c) | gemeinsame Schlange (s) | nur Köpfe (s) | σ = 0,5 | σ = 1 | σ = 2 | σ = 4 |
|---|---|---|---|---|---|---|
| ln10, c = 4 | 95,0 ± 2,5 | 105,2 ± 2,5 | 96,2 (-8,9 ± 0,1) | 99,2 (-6,0 ± 0,1) | **107,0 (+1,8 ± 0,2)** | **119,5 (+14,4 ± 0,3)** |
| ln10, c = 10 | 31,9 ± 1,0 | 42,2 ± 1,0 | 32,4 (-9,8 ± 0,1) | 34,1 (-8,1 ± 0,1) | 39,0 (-3,3 ± 0,1) | **46,9 (+4,7 ± 0,2)** |
| ln10, c = 50 | 3,3 ± 0,2 | 8,0 ± 0,2 | 3,3 (-4,7 ± 0,1) | 3,6 (-4,4 ± 0,1) | 4,6 (-3,4 ± 0,1) | 6,4 (-1,6 ± 0,0) |
| ln15, c = 4 | 155,5 ± 5,2 | 172,6 ± 5,4 | 156,5 (-16,1 ± 0,3) | 160,0 (-12,6 ± 0,2) | 170,8 (-1,8 ± 0,4) | **192,4 (+19,8 ± 0,6)** |
| ln15, c = 10 | 51,2 ± 2,0 | 67,0 ± 2,1 | 51,7 (-15,3 ± 0,2) | 53,4 (-13,6 ± 0,2) | 59,9 (-7,1 ± 0,1) | **73,3 (+6,3 ± 0,3)** |

## Handbeispiel: fünf Kunden, zwei Kassen

Von Hand gerechnet (`tests/test_handbeispiele.py`) und in der App (Reiter 1) nachrechenbar. Bedienzeit 20 s + 3 s je Artikel; bei Gleichstand gilt die kleinere Kassennummer; beim Wechseln sind alle Kunden aufmerksam. Wartezeit = Ankunft bis Bedienbeginn.

| Kunde | Ankunft (s) | Artikel | Bedienzeit (s) | Wartezeit nur Köpfe (s) | Wartezeit Artikelzahl (s) | Wartezeit Restarbeit = gemeinsame Schlange (s) | Wartezeit Wechseln (s) |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 30 | 110 | 0 | 0 | 0 | 0 |
| 2 | 10 | 2 | 26 | 0 | 0 | 0 | 0 |
| 3 | 20 | 2 | 26 | 90 | 16 | 16 | 16 |
| 4 | 40 | 2 | 26 | 0 | 22 | 22 | 70 |
| 5 | 45 | 10 | 50 | 21 | 43 | 43 | 17 |
| Summe | | | | 111 | 81 | 81 | 103 |

Kunde 3 (t = 20 s) sieht an beiden Kassen einen Kunden; beim Gleichstand geht er zu Kasse A hinter den Großeinkauf von Kunde 1 (Ende bei 110 s): 90 s Wartezeit bei „nur Köpfe“. Beim Wechseln geht Kunde 2 um t = 36 s, Kasse B ist leer, A hat 2 Kunden: Kunde 3 wechselt nach B (16 s). Kunde 4 (t = 40 s) sieht dann je einen Kunden an A und B, geht bei Gleichstand zu A hinter Kunde 1 und wartet 70 s; in der gemeinsamen Schlange bekäme er die um 62 s frei werdende Kasse B und wartete 22 s. Die Summe beim Wechseln (103 s) liegt zwischen der gemeinsamen Schlange (81 s) und „nur Köpfe“ (111 s); je Kunde ist das Wechseln nicht gleich der gemeinsamen Schlange (in den Läufen der Studie gilt die Gleichheit nur im Mittel).

## Ehrliche Grenzen

**Annahmen (alles erfunden, keine Handelsdaten, keine Zahl „typisch für Supermärkte“):**

* Eine Filiale mit c gleichen Kassen, je Kasse eine Schlange nach dem Prinzip „wer zuerst kommt, wird zuerst bedient“ (FIFO). Poisson-Ankünfte; die Last je Kasse ρ ist Ankunftsrate mal mittlere Bedienzeit durch c.
* Bedienzeit: exponentiell mit Mittel 60 s, oder Warenkorb: Artikelzahl lognormal (gerundet, 1 bis 200; „ln10“: Median 8, Streuung 1; „ln15“: Median 5, Streuung 1,5), Bedienzeit = 20 s + 3 s je Artikel. Alle Parameter sind Annahmen und nicht gelesen oder gemessen.
* Zähleinheit ist die **Wartezeit** (Ankunft bis Bedienbeginn, in Sekunden). Die ersten 10 % der Kunden jedes Laufs zählen nicht (Einschwingzeit). Alle Regeln eines Laufs sehen dieselben Ankünfte und Wagen (gepaarter Vergleich).
* Die Kundschaft wählt einmal beim Anstellen; wer wechselt, verliert seinen Platz. Der Schätzfehler σ der Restarbeit und der Anteil q der aufmerksamen Kundschaft sind **Modellparameter**, kein Befund über Menschen.
* „Langsamere Bediener“ steht für Selbstbedienungskassen nur als Annahme: alle Kundschaft benutzt sie, gleiche Zahl von Stationen, Bedienzeit mal Faktor f. Ob Selbstbedienung die Wartezeit im Feld senkt oder erhöht, sagt diese Demo nicht.

**Grenzen:**

* Nicht modelliert: Abwanderung (Balking), Wechselkosten, eigenes Tempo oder Verhalten der Kundschaft, nichtstationäre Ankünfte und Schübe, Personalplanung und Kosten, mehr als eine Kassenart, gemischte Nutzung von Selbstbedienung.
* Die Studie hat 10 gepaarte Läufe je Zelle; Standardfehler aus so wenigen Läufen sind grobe Spannen. „Nicht zu unterscheiden“ heißt: Differenz höchstens 3 Standardfehler. Das ist eine Festlegung der Demo, ohne Fehlerniveau, ohne Annahme über die Verteilung des Standardfehlers und ohne Korrektur für die vielen Vergleiche.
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

## Tests

269 Tests (`pytest tests/`):

* **Orakel** (unabhängiger Rechenweg, `tests/test_oracle_*.py`): Erlang C (Erlang-B-Rekursion) gegen die Geburts-Sterbe-Kette bis c = 200; Zufallszuteilung gegen M/M/1 und Pollaczek-Chintschin; „nur Köpfe“ bei c = 2 und 3 gegen die gelöste, abgeschnittene Markov-Kette; Restarbeit-Wahl gegen die gemeinsame Schlange und gegen eine zweite Umsetzung mit expliziten Schlangen; Wechseln gegen eine zweite Umsetzung mit Schlangenlisten; gemeinsame Schlange gegen eine explizite Ereignissimulation; Warenkorbverteilung gegen `scipy.stats`; Mittel und Variationskoeffizient aus der Verteilung; SplitMix64 gegen eine unabhängige Ganzzahlrechnung und die unveränderte Vorlage; eigener Logarithmus gegen `decimal`.
* **Handbeispiele** (`tests/test_handbeispiele.py`, von Hand gerechnet): fünf Kunden an zwei Kassen unter allen Regeln, die täuschende Artikelzahl, Erlang C für c = 2 über zwei Rechenwege, langsamere Bediener, Last der strikten Express-Kasse, Kipp-Faktor.
* **Eigenschaften und Randfälle:** Wartezeit nie negativ, Bedienbeginn der gemeinsamen Schlange in Ankunftsreihenfolge, nie mehr als c Kunden in Bedienung, Arbeitserhaltung (und ihr Fehlen bei „nur Köpfe“), eine Kasse: alle Regeln gleich, q = 0 ist „nur Köpfe“, σ = 0 ist die gemeinsame Schlange, gepaarte Läufe teilen Ankünfte und Warenkörbe; leere und kleine Instanzen, Gleichstände, Reglerextreme.
* **Verdikte und Statistik:** jede Schwelle und jede Zahl der Verdikt-Texte an von Hand gesetzten Werten; Mittel, Standardfehler, gepaarte Differenz und Verhältnis von Hand gerechnet.
* **Studie:** Aufbau und Vollständigkeit von `slw_study.json`; Kontrollwerte mit dem eigenen Erzeuger neu gerechnet (enges Band, nicht bitgenau); Abgleich der gemeinsamen Schlange mit Erlang C an der Datei.
* **Claims und README:** jede Zahl der README aus der Studie neu gerechnet und im Text wiedergefunden (`tests/test_claims.py`); keine Platzhalter, gleicher Annahmen-Text, gleiche Begriffs-, Symbol- und Rand-Texte in App und README, Dateistruktur gegen den Ordner; Handbeispiel- und Schätzfehler-Tabelle der README aus dem Code und der Studie neu gerechnet.
* **Oberfläche:** AppTest-Rauchtest (jeder Button, jeder Regler am Minimum und Maximum), alle drei Reiter und alle Arten der Express-Kasse, Presets, Layout (Schnellstart in der Seitenleiste, aktives Preset hervorgehoben), Footer, Laufzeit-Importe, Neuladen der Hilfsmodule.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App: drei Reiter, Expander „In einfachen Worten“ (mit Link auf die Erklärseite), „Wie wir das erreichen“, „Annahmen, Grenzen und bekannte Probleme“, „Mathematische Formulierung“ |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit-Bibliotheken (ungepinnt); dazu pytest und scipy (nur Test) |
| `slw_constants.py` | Regler-Grenzen, Modellparameter, Farben, Presets |
| `slw_rng.py`, `slw_random.py` | SplitMix64 (unveränderte Vorlage) und der Strom mit Gleichverteilten, Exponential- und Normalzahlen |
| `slw_model.py` | Bedienzeitmodelle (exponentiell, Warenkorb) und die gepaarten Eingaben eines Laufs |
| `slw_sim.py` | Simulation: Wahlregeln, Wechseln, Express-Kasse, Vorfahrt, gemeinsame Schlange |
| `slw_exact.py` | exakte Größen: Erlang C, Zufallszuteilung, Kipp-Faktor, Last der Express-Kasse |
| `slw_stats.py` | Mittel, Standardfehler, gepaarte Differenz, Verhältnis, Quantil, Urteil über Differenzen |
| `slw_study.py`, `slw_study.json` | Erzeuger und eingefrorene Studie (Leiter, Schätzfehler, Express) |
| `slw_evaluation.py` | Kennzahlen, Live-Rechnungen, Tabellen und Verdikt-Funktionen |
| `slw_texts.py` | Text „Annahmen, Grenzen und bekannte Probleme“ (App und README wörtlich gleich) |
| `slw_presets.py`, `slw_layout.py`, `slw_visualization.py` | Permalink und Presets, fester Kopf, Plotly-Abbildungen |
| `tests/` | Orakel, Handbeispiele, Eigenschaften, Randfälle, Verdikte, Claims, Studie, Presets, Layout, AppTest-Smoke, Footer |
| `BAUSTAND.md` | Stand des Baus, Abweichungen vom Plan, offene Punkte |

## Bewusst nicht umgesetzt

* **Reiter „Bedienertempo“** (Selbstbedienung als langsamere Bediener): nur eine Zeile unter Reiter 1; die Wahlregeln bei gleichen Kassen vergleicht `power-of-d-demo`.
* **Abwanderung** (Balking, `erlang-a-demo`), **Anreize und Spieltheorie** der Kundschaft (hier wählt sie nur, wohin, nicht ob), Wechselkosten, nichtstationäre Ankünfte, Personalplanung und Kosten.
* **Feldzahlen als Eichung:** keine Zahl der Literatur wird als Beleg verwendet.
* **Neu gemessen wird d = 2** (zwei zufällige Schlangen ansehen) **nicht**; dafür gibt es `power-of-d-demo`.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit und Plotly; Simulation und Auswertung in reinem Python.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zum Thema: [Handel und Filiale](https://sebastianhanisch.net/handel-filiale-optimierung.html).
