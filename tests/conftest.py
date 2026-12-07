"""Gemeinsame Fixtures: die Handbeispiele, an denen jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def svc_of(items):
    """Bedienzeit 20 s + 3 s je Artikel (die Warenkorb-Konstanten der Demo)."""
    return [20.0 + 3.0 * k for k in items]


@pytest.fixture
def hand1():
    """Fünf Kunden, zwei Kassen: (Ankunft in s, Artikel). Von Hand gerechnet in tests/test_handbeispiele.py."""
    arr = [0.0, 10.0, 20.0, 40.0, 45.0]
    items = [30, 2, 2, 2, 10]
    return arr, items, svc_of(items), [0.0] * 5      # letztes: Gleichverteilte für Gleichstände (0 = kleinere Kassennummer)


@pytest.fixture
def hand2():
    arr = [0.0, 60.0, 100.0]
    items = [30, 12, 1]
    return arr, items, svc_of(items), [0.0] * 3
