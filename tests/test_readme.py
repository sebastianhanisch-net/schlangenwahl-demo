"""README und App teilen Texte und Dateinamen: keine Platzhalter, derselbe Annahmen-Text, jede Datei der Tabelle gibt es und jede Quelldatei steht in der Tabelle."""

import os
import re
from pathlib import Path

from streamlit.testing.v1 import AppTest

from slw_texts import ASSUMPTIONS_MARKDOWN

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def test_readme_hat_keine_platzhalter():
    assert "TODO" not in README
    assert not re.search(r"\bgeplant\b|\bnoch nicht gebaut\b", README)


def test_annahmen_text_steht_wortgleich_in_readme_und_in_der_app():
    assert ASSUMPTIONS_MARKDOWN.strip() in README
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=TIMEOUT)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    exp = next(e for e in at.expander if e.label == "⚠️ Annahmen, Grenzen und bekannte Probleme")
    assert exp.markdown[0].value.strip() == ASSUMPTIONS_MARKDOWN.strip()


def test_begriffe_symbole_und_raender_stehen_wortgleich_in_der_app():
    from slw_texts import BEGRIFFE_MARKDOWN, RAND_MARKDOWN, SYMBOLE_MARKDOWN
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=TIMEOUT)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    values = [m.value.strip() for m in at.markdown]
    for text in (BEGRIFFE_MARKDOWN, RAND_MARKDOWN, SYMBOLE_MARKDOWN):
        assert text.strip() in values
        assert text.strip() in README


def test_die_drei_standardexpander_und_die_drei_reiter_sind_da():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=TIMEOUT)
    at.run()
    labels = [e.label for e in at.expander]
    for title in ("🔧 Wie wir das erreichen – vollständiger Methodenvergleich", "⚠️ Annahmen, Grenzen und bekannte Probleme", "📐 Mathematische Formulierung"):
        assert title in labels
    assert "💬 In einfachen Worten" in labels   # Erklärseiten-Block, Zugriff per Titel, nicht per Index
    assert "Bedienertempo" not in README.split("## Bewusst nicht umgesetzt")[0].split("## Messweise und Abgrenzung")[0]   # kein vierter Reiter angekündigt


def test_dateistruktur_der_readme_stimmt_mit_dem_ordner_ueberein():
    table = README.split("## Dateistruktur")[1].split("## ")[0]
    named = set()
    for row in re.findall(r"^\|\s*(`[^|]+`)\s*\|", table, flags=re.M):
        for name in re.findall(r"`([^`]+)`", row):
            named.add(name)
    for name in named:
        if name.endswith("/"):
            assert (ROOT / name).is_dir(), name
        else:
            assert (ROOT / name).exists(), name
    for p in ROOT.glob("*.py"):
        assert p.name in named, f"{p.name} fehlt in der Dateistruktur der README"
    for p in ("slw_study.json", "BAUSTAND.md", "requirements.txt", "requirements-dev.txt"):
        assert p in named or p in " ".join(named), p
