"""Alle drei Reiter und alle Arten der Express-Kasse laufen ohne Fehler und zeigen ihr Verdikt (der allgemeine Rauchtest in test_app.py startet nur den ersten Reiter)."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import slw_constants as C

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))
TABS = ("1 · Wer sieht was?", "2 · Wechseln", "3 · Express-Spur")


def _run(tab, **state):
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.session_state["reiter"] = tab
    for k, v in state.items():
        at.session_state[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _texts(at):
    out = []
    for group in (at.info, at.success, at.warning, at.error):
        out += [e.value for e in group]
    return out


def test_reiter_1_zeigt_drei_verdikte_und_die_nachrechnung():
    at = _run(TABS[0])
    texts = _texts(at)
    assert any("Mehrwartezeit" in t or "nicht von null zu unterscheiden" in t for t in texts)
    assert any("Artikelregel" in t for t in texts)
    assert any("Schätzfehler" in t or "σ" in t for t in texts)
    assert any("Langsamere Bediener" in t for t in texts)
    assert any("Nachrechnung der Verhältnisse von `power-of-d-demo`" in e.label for e in at.expander)


def test_reiter_1_bei_exponentieller_bedienzeit_ist_die_artikelzahl_eine_festlegung():
    at = _run(TABS[0], model_select="exp")
    assert any("per Konstruktion" in t and "keine Messung" in t for t in _texts(at))


def test_reiter_2_zeigt_das_wechseln_verdikt_und_den_hinweis_mittel_gleich_reihenfolge_nicht():
    at = _run(TABS[1])
    texts = _texts(at)
    assert any("Mit Anteil 100 % aufmerksamer Kundschaft" in t for t in texts)
    assert any("Mittel gleich, Reihenfolge nicht" in t and "Wenn alle aufmerksam sind (q = 100 %)" in t for t in texts)


def test_reiter_2_anteil_null_ist_nur_koepfe():
    at = _run(TABS[1], q_select=0.0)
    assert any("niemand wechselt" in t for t in _texts(at))


def test_reiter_3_strikte_express_kasse_bei_den_standardwerten_ist_ueberlastet_und_wird_nicht_als_ergebnis_gelesen():
    at = _run(TABS[2], model_select="ln10", c_slider=4, rho_select=0.8)
    assert any("Überlastet" in t for t in [e.value for e in at.error])


@pytest.mark.parametrize("mode", ["free", "priority"])
def test_reiter_3_frei_und_vorfahrt(mode):
    at = _run(TABS[2], express_mode=mode)
    texts = _texts(at)
    assert any("mittlere Wartezeit" in t for t in texts)
    assert not at.error


def test_reiter_3_bei_zwei_kassen_gibt_es_genau_eine_express_kasse_und_bei_exponentieller_bedienzeit_keine_koerbe():
    at = _run(TABS[2], c_slider=C.C_MIN, express_mode="free")
    assert any("genau eine Express-Kasse" in c.value for c in at.caption)
    at = _run(TABS[2], model_select="exp")
    assert any("keine Warenkörbe" in t for t in _texts(at))
