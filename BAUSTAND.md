# BAUSTAND schlangenwahl-demo (Stück 4 der Seite „Handel und Filiale“)

Stand 2026-12-07, Session `bau-schlangenwahl2` (setzt den Bau der Session `bau-schlangenwahl` fort). Nichts committet, nichts gepusht, kein Repo auf GitHub, nicht deployt, keine Website-Änderung, kein Browser-Lauf, kein Docker, keine Downloads. Freigabe des Nutzers: nur der lokale Bau. Der Claim `bau-schlangenwahl` (Vorgänger) steht noch auf dem Ordner; `claim … --session bau-schlangenwahl2` wurde vom Werkzeug abgelehnt (nicht erzwungen), der Claim ist also nicht freigegeben.

Name `schlangenwahl-demo`, Präfix `slw_`, Port 11254 (vorgesehen; die App läuft über `streamlit run app.py`, nichts belegt). Vorgaben des Plans „Entschieden“: drei Reiter, „Bedienertempo“ entfällt (eine Zeile unter Reiter 1 plus Verweis auf `power-of-d-demo`), Voreinstellung c = 6, c = 10 als zweites Preset.

## Bestandsaufnahme zu Beginn (Schritt 1) und Stand jetzt

| Teil | Beginn | Jetzt |
|---|---|---|
| Kern (`slw_constants/rng/random/model/sim/exact/stats`) | fertig | unverändert (nur ein Lint-Kommentar in `slw_model.py`) |
| Studie `slw_study.py` + `slw_study.json` (10 Läufe je Zelle) | fertig | unverändert; Neu-Rechnen geprüft (siehe unten) |
| `slw_evaluation.py`, `slw_presets.py`, `slw_layout.py`, `slw_visualization.py`, `modul_frisch.py` | fertig | unverändert (ein unbenutzter Import entfernt) |
| `app.py`, drei Reiter | fertig | Texte angepasst, Erklärtabellen ergänzt (siehe unten) |
| Tests | 210, davon 3 rot (Fehler im Test) | 249 grün |
| README | Gerüst mit 8 TODO-Marken, nannte Dateien, die es nicht gibt | vollständig, ohne TODO |
| `tests/test_claims.py`, `tests/test_readme.py`, `tests/test_reiter.py` | fehlten | neu |
| Text „Annahmen, Grenzen und bekannte Probleme“ (`slw_texts.py`) | fehlte | neu, App und README wortgleich |
| `BAUSTAND.md` | fehlte | diese Datei |

## Änderungen am Vorhandenen (nur wo falsch, mit Begründung)

1. `tests/test_properties.py::_max_concurrent`: `a + (letztes Ende − a)` rundet um ein Ulp, dadurch zählte der Test bei c = 1 zwei gleichzeitig Bediente. Toleranz 1e-9 s am Intervallende. Der Code der Simulation ist nicht falsch.
2. `tests/test_properties.py::test_ohne_arbeitserhaltung…`: Instanz mit mittlerem Abstand 8 s war überlastet (Last je Kasse über 5), also nie eine freie Kasse. Jetzt Last 0,91 je Kasse.
3. `tests/test_stats.py::test_gepaarte_differenz_ist_enger…`: Behauptung galt für die gewählten Daten nicht (b = 0,5 mal a). Jetzt b = 0,9 mal a, Bedingung „unter dem halben kleineren Einzel-Standardfehler“.
4. `tests/test_verdicts.py::test_verdict_heads_nicht_stabiles_verhaeltnis…`: Testdaten lagen im Zweig „nicht von null zu unterscheiden“, der kein Verhältnis nennt. Daten so geändert, dass die Differenz klar ist und nur das Verhältnis unstabil.
5. `app.py`: „Beweis und Test unter 📐“ zu „Begründung unter 📐, Test in `tests/`“ (es wird nichts bewiesen); „gleiche Folgen unter Windows und Linux“ zu „eigener Logarithmus, damit gleiche Zufalls-Seeds dieselben Folgen liefern“ (Linux ist nicht geprüft); „FIFO je Schlange“ in der Testliste ersetzt (kein Test dafür; jetzt Test auf Ankunftsreihenfolge der gemeinsamen Schlange, neu in `test_properties.py`); Expander „Grenzen und Quellen“ ersetzt durch den Standard-Expander „⚠️ Annahmen, Grenzen und bekannte Probleme“ (Text aus `slw_texts.py`); zwei Erklärtabellen in „Die Regeln“ (Bedienzeit-Auswahl mit gerechneten Mittelwerten, Art der Express-Kasse).
6. `slw_model.py` (Zeile 18) und `slw_study.py` (Zeile 336): `# lint-ok: dezimalpunkt` (Zahl im Quelltext, Schlüssel der Datei). `slw_evaluation.py`: unbenutzter `import math` entfernt (ruff).

## Tests

249 Tests, alle grün (Test-venv, ein Kern, rund 60 s). Davon **Orakel 49** (`test_oracle_schlangenwahl.py` 39, `test_oracle_model.py` 10; dazu 4 Erlang-C-Abgleiche an der Studiendatei in `test_study.py`), **Handbeispiele 8** (`test_handbeispiele.py`), Claims 24, README 4, Reiter 8, Eigenschaften 29, Randfälle 11, Verdikte 18, Statistik 13, Studie 45, Presets 6, Layout 12, Footer 2, Laufzeit-Importe 1, `modul_frisch` 16, AppTest-Smoke 3 (Vorlage unverändert, `diff` gegen `tools/templates/test_app_smoke.py` leer).
Prüfwerkzeuge ohne Befund: `text_lint.py --demos … --strict` (0 Fehler, 0 Warnungen), `readme_links.py --offline` (0), `readme_test_counts.py check` (ok, 249), `readme_claims.py` (128 Kennzahlen, 0 unbelegt), `readme_app_numbers.py` (zwei Zahlen nur in der App: Faktoren exp(0,5) und exp(4), jetzt in README und Test), ruff (grün), `grep TODO` (keine Marke in README und Quellen), `grep "or True" tests` (nichts).

## Kernzahlen: Neumessung (10 Läufe, Studie der Demo) gegen Plan

Jede Zahl der README steht in `tests/test_claims.py`. Abweichungen vom Plan (es gilt die Neumessung):

| Größe | Plan (4 bis 6 Läufe der Vormessung) | Neumessung dieser Demo |
|---|---|---|
| Köpfe ÷ gemeinsam, exp, ρ = 0,9, c = 4 / 10 / 50 / 200 | 1,13 / 1,38 (1,35) / 2,38 / 4,05 (4,36) | 1,14 / 1,37 ± 0,01 / 2,38 ± 0,04 / 3,97 ± 0,08 |
| dasselbe bei ρ = 0,8, c = 200 | 8,04 ± 0,46 (11,6 in Messung A) | 7,72 ± 0,66 (exp), Wartezeit 0,003 s |
| Abstand in s (exp, ρ = 0,9) | 14,9 / 14,1 / 6,5 / 0,95 (Messung A) | 16,2 / 14,5 / 5,9 / 0,8 |
| Rückblick „bessere Schlange“ (exp, ρ = 0,9) | 45 / 45 / 17 / 2 % | 45 / 44 / 16 / 2 % |
| Artikelzahl gegen Köpfe, 21 Zellen | 15 besser, 5 schlechter, 1 gleich | 15 / 5 / 1, **aber zwei Zellen tauschen die Seite** (Grenze 3 Standardfehler): ln15, c = 4, ρ = 0,9 ist hier „nicht zu unterscheiden“ (+0,4 ± 0,3 s), ln15, c = 10, ρ = 0,95 hier „schlechter“ (+1,2 ± 0,4 s, 3,2 Standardfehler) |
| Anteil der Lücke, den die Artikelzahl bei c ≥ 50 schließt | 38 bis 82 % (8 Zellen) | 40 bis 82 % (9 Zellen, jetzt mit ln10, c = 200, Last 80 %: 77 %, Lücke dort nur 0,015 s) |
| Schätzfehler σ = 0,5 (5 Zellen) | +0,6 bis +1,6 % | +0,6 bis +1,5 %; σ = 2 über „nur Köpfe“ nur bei ln10, c = 4 (wie im Plan); σ = 4 über „nur Köpfe“ in 4 von 5 Zellen |
| Wechseln (q = 1) gleich gemeinsamer Schlange | 24 von 24 und 16 von 16 | 27 von 27 (c = 4, 10, 50), schließt 99 bis 102 % der Lücke |
| Wechsel je Kunde | 0,08 bis 0,36 | 0,07 bis 0,43 |
| 95-%-Quantil beim Wechseln gegen gemeinsam | −1 bis +19 % (Plan) bzw. −4 bis +23 % (Nachprüfung) | −12 bis +39 % (24 Zellen mit Quantil über 5 s; die Spanne ist breiter, weil c = 50 und Last 95 % dabei sind) |
| q = 50 % / 75 %, exp, ρ = 0,9, c = 4 / 10 / 50 | 46 / 28 / 11 und 72 / 53 / 24 % | 46 / 28 / 10 und 72 / 53 / 24 % |
| Express strikt, Standardwerte | 10 von 10 überlastet | 8 von 8 überlastet (Last der Express-Kasse 1,08 bis 3,24); abgestimmt 8 von 8 schlechter (+7,7 bis +65,4 s) |
| Express frei, Standard / abgestimmt | 4 schlechter, 2 gleich, 4 besser / 7 besser, 3 gleich | 4 schlechter, 1 gleich, 3 besser / 7 besser, 1 gleich (8 statt 10 Zellen: c = 50 fehlt, ρ = 0,95 fehlt) |
| Express frei, bester Gewinn | −13 % (abgestimmt) | −20 % (ln15, c = 4, ρ = 0,9, Grenze 30, 2 Express-Kassen); das Raster der Abstimmung ist hier ein anderes (Grenze 30 ist drin) |
| Vorfahrt | 10 von 10 besser (bis −52 % bei ln10, c = 10, ρ = 0,9) | 8 von 8 besser, Standard −62 % bis −38 %, abgestimmt −64 % bis −43 % |
| Kipp gegen Zufall, ρ = 0,9 | 4,9 % (c = 2) bis 9,9 % (c = 200) | 7,4 % (c = 4) bis 9,9 % (c = 200); c = 2: 4,9 % |
| Kipp gegen „nur Köpfe“, ρ = 0,9 / alle ρ | 0,7 bis 4,1 % / 0,1 bis 7,5 % | 0,8 bis 3,9 % / 0,1 bis 7,2 % (Wartezeit); Gesamtzeit 0,04 bis 4,2 % |
| cv² ln10 | 0,67 (Nachprüfung: 0,70) | 0,70 |

Nachprüfung (Block oben im Plan) eingehalten: M1 („3 von 5 weichen ab, Ursache offen“) nicht übernommen; die Nachrechnung der Linie steht als Gegenüberstellung ohne Urteil (README und App); „+5 bis +98 %“, „f ≈ 1,03 bis 1,15“, „5 bis 9 %“ nicht verwendet; Express-Gewinn nur mit Rasterangabe; „Rest unter Erlang C ist Zufall“ nicht behauptet (nur: in den Zellen nicht zu unterscheiden); Whitt und Naor nur Kurzfassung; keine Feldzahlen als Beleg; „Selbstbedienung verkürze die Wartezeit“, „Express-Schwelle 15 Artikel“, „Pooling schadet nie“ nicht geschrieben.

## Neu-Rechnen der Studie

* `python slw_study.py --check`: erster Lauf dreier Zellen (ln10|4|0,9, exp|10|0,9, ln15|10|0,95, volle Länge) bitgleich zur Datei (6 von 6 Werten ok).
* Zusätzlich per Skript (nicht in der Suite, Scratch): Lauf 0 von ln10|4|0,9 (Köpfe, Artikel, Rückblick, p95, Wechseln q = 0,5 und 1,0 mit Wechseln je Kunde), Schätzfehler σ = 2 (ln10|4|0,9), Express (std_free, std_priority, tuned_free von ln10|4|0,8) bitgleich (19 von 19 Werten ok). Die Datei ist neuer als alle Quelldateien der Simulation.
* Die Suite rechnet nur kleine Kontrollwerte neu (Band 1e-9, `test_study.py`), damit sie auf Linux nicht an der letzten Binärstelle kippt.

## Entscheidungen (konservativ, ohne Rückfrage)

* Studie nicht neu erzeugt: 10 gepaarte Läufe je Zelle genügen dem Plan (mindestens 8), die Datei ist konsistent mit dem Code.
* Nachrechnung der Linie ohne Urteil „stimmt/weicht ab“, weil die Zahlen von `power-of-d-demo` keine Standardfehler je Zelle haben und die Standardfehler aus zehn Läufen selbst grob sind (so schreibt es auch die Nachprüfung vor).
* Expander „Grenzen und Quellen“ zu dem Portfolio-Standard-Expander umgebaut (Annahmen / Grenzen / bekannte Probleme, dazu die Quellen mit Lesestufe). Der Text steht in `slw_texts.py` und wörtlich in der README (Test).
* README ohne Namen späterer Stücke (kein Hinweis auf die Seite „Handel und Filiale“ oder Stück 5), weil die Seite noch nicht veröffentlicht ist; die Live-Adresse steht schon im Kopf (Gerüst), die App ist noch nicht deployt.
* Footer: Platzhalter des Gerüsts (Portfolio-Absatz mit Link auf `demos.html`) bleibt; `set_demo_footer.py` setzt voraus, dass die Demo auf der Website eingetragen ist (`add_demo.py`), das ist nicht freigegeben. Der Footer-Test (Struktur) ist grün.
* CI-Workflow aus dem Gerüst unverändert (Python 3.12 in der CI); die Streamlit-App selbst ist auf 3.14 vorgesehen (Einstellung beim Deploy, nicht in dieser Demo).
* Live-Rechnung: vier Läufe zu je 15.000 Kunden; ein Reiter rechnet in den AppTests (Test-venv) in rund 1 bis 3 s. Das ist keine Zusage für die Cloud (nicht in README und App).

## Unsicher oder offen

* **Grenzfälle der 3-Standardfehler-Regel:** ln15, c = 4, ρ = 0,9 (Artikelzahl, 1,7 Standardfehler) und ln15, c = 10, ρ = 0,95 (3,2 Standardfehler) kippen mit anderen Zufalls-Seeds vermutlich; die Zählung „15 / 5 / 1“ ist an diese Datei gebunden.
* **Standardfehler des Verhältnisses** (Delta-Methode, 10 Läufe) sind grob; die Nachprüfung hielt „±0,01“ bei c = 10 für zu klein. README und App sagen „grob“; das Verhältnis in der Zelle ln10, c = 200, ρ = 0,8 wird als nicht stabil gekennzeichnet, in der exponentiellen Zelle (7,72 ± 0,66, 8,5 % relativ) knapp unter der Grenze von 10 % als stabil.
* **Express** nicht bei c = 50, 200 und ρ = 0,95 gemessen; **Wechseln** nicht bei c = 200; **ln15** nicht bei c = 200; **Schätzfehler** nur ρ = 0,9 und nur Warenkorb (alles in „Grenzen“ genannt). M2 (Artikelzahl entkoppelt von der Bedienzeit): bei exponentieller Bedienzeit ist „Artikelregel = nur Köpfe“ eine Festlegung, keine Messung (App und README sagen es).
* **Deutungen:** Warum die Artikelregel bei wenigen Kassen und hoher Last schlechter ist („Bediente voll gezählt“), ist eine Deutung. Die Wechseln-Gleichheit im Mittel ist eigene Herleitung (Arbeitserhaltung), gemessen, nicht bewiesen; die App sagt es.
* **Quellen** nicht im Original gelesen (Lesestufen aus dem Plan übernommen; Whitt, Naor, Rothkopf/Rech, Wang/Zhou, Kwak nur Kurzfassung). Keine Aussage der Demo beruht darauf.
* **Nicht geprüft** (Auftraggeber): Browser-Lauf (Darstellung, Plotly-Klicks lösen in AppTest nichts aus, KaTeX-Formeln im 📐-Expander; `text_lint` meldet keinen `katex-prozent`-Fund), Linux-Check/Docker (Neu-Rechnen-Tests sind als Band angelegt), Streamlit-Deploy, Website-Einbindung, Erklärseite, `set_demo_footer.py`, `portfolio_audit`, Anlegen des Repos in `sebastianhanisch-net`, Port 11254 gegen `.claude/launch.json` (nicht angelegt).
* Die Presets-Hilfe „Zehn Kassen … ist auch die kleinste Größe der Linie“ stützt sich auf die README von `power-of-d-demo` (10, 50, 200 Spuren); nicht neu geprüft.

## Befehle zum Nachrechnen

Alle mit `C:/Users/sebas/Claude Code Projects/_venvs/test/Scripts/python.exe -X utf8` im Demo-Ordner, `OMP_NUM_THREADS=1`, `< /dev/null`:

* `-m pytest tests -q -p no:cacheprovider` (249 Tests, rund 60 s)
* `slw_study.py --check` (Kontrolle gegen die Datei); `slw_study.py --part ladder|noise|express|selfcheck` erzeugt die Abschnitte der Datei neu (ladder mehrere Minuten, express länger; schreibt nur den eigenen Abschnitt, vorhandene Zellen werden übersprungen)
* aus dem Website-Repo: `tools/text_lint.py --demos <Ordner> --strict`, `tools/readme_links.py --offline --demos <Ordner>`, `tools/readme_claims.py <Ordner>`, `tools/readme_test_counts.py check schlangenwahl-demo`, `ruff check .` (im Demo-Ordner)

## Nach der Aussagenprüfung (2026-12-07, Paket P4)

Nur Texte geändert, keine Rechnung, keine Studie, kein Commit, kein Push.

* **README:** „Jede Zahl“ zu „Jede Messzahl“ mit gekennzeichneten Ausnahmen (Zahlen aus `power-of-d-demo`, Testzahlen); Abstandsaussage (Verhältnis wächst in 9 von 9 Reihen, der absolute Abstand sinkt erst für c ≥ 10, von 4 auf 10 steigt er in 4 von 9 Reihen leicht); Zelle ln15, c = 4, Last 90 % als „nicht erkannt“ statt „gleich“ gekennzeichnet; „Bei vielen Kassen“ zu „Bei 50 Kassen“ (200 nicht gemessen); Testzahl 249 auf 254.
* **App:** Verhältnis/Abstand-Satz in Reiter 1; Info-Kasten in Reiter 2 gilt nur für q = 100 %; Bildunterschrift in Reiter 2 nennt die Spannen bei 50 Kassen statt „kleiner Teil“ und „nicht linear“; Verdikt Schätzfehler „schlechter als gar keine („nur Köpfe“)“ statt „wertlos“ (bei c = 50 liegt sogar σ = 4 unter „nur Köpfe“); Preset-Hilfe „Filiale mit 10 Kassen“ nennt die Größen der Linie (4, 10, 50, 200) statt „kleinste Größe“ (falsch: die kleinste ist 4).
* **Tests:** fünf neue Tests in `tests/test_claims.py` (Zählung aus der Studie: 9 von 9 Reihen Verhältnis, 9 von 9 Abstand ab c = 10, die 4 steigenden Reihen; Zelle ln15 c = 4 Last 90 %; q < 100 % schließt höchstens 72 % der Lücke; Schätzfehler-Verdikt; Preset-Hilfe), zwei Test-Wortlaute angepasst (`test_claims.py`, `test_reiter.py`). Stand: 254 Tests, alle grün; `text_lint` 0 Fehler, 0 Warnungen; `readme_test_counts` ok.
* **Nicht übernommen:** (1) Shunko, Niederhoff und Rosokha „mit zwei Replikationen, die den Befund nicht bestätigten“ (README Zeile 85, `slw_texts.py`): vom Bericht nicht belegbar, aber auch nicht widerlegt; die Quelle wurde nicht eingesehen, deshalb unverändert. Offen: Replikation mit Autoren und Jahr nennen oder den Halbsatz streichen. (2) Optionale Angabe der Bedienzeit-Größe in README Zeile 55 (+8,0 % bis +11,0 %): nicht nachgerechnet, ausgelassen. (3) Der Vorschlag, in der Preset-Hilfe die kleinste Größe von `power-of-d-demo` zu nennen: dort nicht nachgeprüft, stattdessen eine belegte Aussage über die Größen der Linie. (4) Aussage zur Express-Kachel: keine Kachel, keine Änderung.
* **Codeverdacht:** keiner.

## Nach dem Schreiben der Erklärseite (2026-12-07)

Nur Texte, Tests und Konstanten-Beschriftungen; keine Rechnung, keine Studie, kein Commit, kein Push. Stand: 268 Tests, alle grün; `text_lint` 0 Fehler, 0 Warnungen; `readme_claims` 224 Kennzahlen, 0 unbelegt.

* **README und App:** Warenkorbverteilung (offene Ränder, Normierung nur Rundung), Kunden je Lauf, Festlegung „höchstens 3 Standardfehler“ (kein Fehlerniveau, keine Korrektur für mehrere Vergleiche), Kipp-Faktor (feste Ankunftsrate, Referenz, zwei Maße desselben f*, Gesamtzeit), Handbeispiel und Tabelle der fünf Schätzfehler-Zellen, Vorfahrt „Standard“ und „abgestimmt“, Begriffe und Symbole (Texte in `slw_texts.py`, wortgleich in App und README), „Lauf für Lauf“ nur für c = 1, 2, 3 und 5 geprüft, Wechseln bei 50 Kassen mit den gemessenen Anteilen, zweiter Grenzfall der Zählung 15 / 5 / 1, Express-Standardwerte in der Befundzeile, Fragetitel und Autorensprache („Plan“, „Linie“) bereinigt.
* **Nicht geändert (Entscheidung des Nutzers):** Symbole (k, s, cv², μ), Anrede „Du“, Quellenangaben (keine Titel oder Fundstellen ergänzt), der Halbsatz zu Shunko, Niederhoff und Rosokha.
* **Offen:** Shunko-Halbsatz (belegen oder streichen); Titel und Fundstellen der Quellen; ob die gemeinsame Schlange ohne Vorfahrt als zweiter Maßstab in die README-Zeile zur Vorfahrt kommt (die Werte liegen in der Studie, `baseline.pooled`, und stehen in der App über der Tabelle in Reiter 3); ob die Lauflänge für ln15 bei c = 200 genügt (die Zelle ist nicht gemessen, ein Test auf ausreichende Lauflänge fehlt).
