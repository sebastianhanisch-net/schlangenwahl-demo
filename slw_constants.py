"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets. Alle Zahlen des Modells sind erfunden (Anwendungsbeispiel, keine Beratung)."""

# --- Modell -------------------------------------------------------------------------------------------------------------------------------
EXP_MEAN_S = 60.0                                   # exponentielle Bedienzeit: Mittel in Sekunden
BASKET_S0, BASKET_S1, BASKET_CAP = 20.0, 3.0, 200   # Warenkorb: Bedienzeit = 20 s + 3 s je Artikel, Artikelzahl 1 bis 200
BASKET_PARAMS = {"ln10": (8.0, 1.0), "ln15": (5.0, 1.5)}   # (Median der Artikelzahl, Streuung σ der Logarithmen)
MODELS = ("ln10", "ln15", "exp")
MODEL_LABELS = {
    "ln10": "Warenkorb ln10 (Median 8 Artikel, σ = 1,0)",
    "ln15": "Warenkorb ln15 (Median 5 Artikel, σ = 1,5: schwerer Tail)",
    "exp": "Exponentiell (Mittel 60 s, Artikelzahl ohne Wirkung)",
}
BURN_FRACTION = 0.10                                # die ersten 10 % der Kunden werden nicht ausgewertet (Einschwingzeit)

# --- Regler -------------------------------------------------------------------------------------------------------------------------------
C_MIN, C_MAX, DEFAULT_C = 2, 12, 6                  # Kassen je Filiale (live gerechnet); die Größen 4, 10, 50, 200 sind vorgerechnet
LINIE_C = (4, 10, 50, 200)
RHOS = (0.8, 0.9, 0.95)                             # Last je Kasse ρ = λ·E[S]/c, die vorgerechneten Raster
DEFAULT_RHO = 0.9
DEFAULT_MODEL = "ln10"
SEED_MAX, DEFAULT_SEED = 999999, 2026
LIVE_RUNS = 4                                       # Läufe je Live-Rechnung (gepaart); Standardfehler aus den Läufen
LIVE_N = 15000                                      # Kunden je Live-Lauf
EXPRESS_K_MIN, EXPRESS_K_MAX, DEFAULT_EXPRESS_K = 2, 30, 10
EXPRESS_N_MAX = 3
Q_STEPS = (0.0, 0.25, 0.5, 0.75, 1.0)               # Anteil der aufmerksamen Kundschaft beim Wechseln
SIGMAS = (0.5, 1.0, 2.0, 4.0)                       # Schätzfehler der Restarbeit (Modellannahme, kein Befund über Menschen)

# --- Abstimmung und Messung der vorgerechneten Studie (siehe slw_study.py) --------------------------------------------------------------
STUDY_FILE = "slw_study.json"

# --- Farben -------------------------------------------------------------------------------------------------------------------------------
COLORS = {
    "random": "#9aa0a6", "heads": "#c1503c", "items": "#d9a441", "sigma": "#8e7cc3", "workload": "#2F6B65",
    "pooled": "#1f3b4d", "jockey": "#4c78a8", "express": "#b05a9c", "priority": "#6a9955",
}

# --- Presets (setzen Modell, Kassenzahl, Last und Zufalls-Seed; die Reiter-Regler in der Hauptfläche gehören nicht zum Szenario) -------------
PRESETS = {
    "Filiale mit 6 Kassen (Voreinstellung)": {"model": "ln10", "c": 6, "rho": 0.9, "seed": DEFAULT_SEED},
    "Filiale mit 10 Kassen": {"model": "ln10", "c": 10, "rho": 0.9, "seed": DEFAULT_SEED},
    "Wenige Kassen, hohe Last": {"model": "ln10", "c": 4, "rho": 0.95, "seed": DEFAULT_SEED},
    "Exponentielle Bedienzeit (wie in power-of-d-demo)": {"model": "exp", "c": 10, "rho": 0.9, "seed": DEFAULT_SEED},
}
PRESET_HELP = {
    "Filiale mit 6 Kassen (Voreinstellung)": "Sechs Kassen, Warenkorb ln10, Last 90 % je Kasse: die Voreinstellung dieser Demo.",
    "Filiale mit 10 Kassen": "Zehn Kassen, Warenkorb ln10, Last 90 % je Kasse; zehn Kassen ist eine der vier vorgerechneten Größen (4, 10, 50, 200).",
    "Wenige Kassen, hohe Last": "Vier Kassen, Warenkorb ln10, Last 95 %: der Bereich, in dem die vorgerechnete Studie die Artikelregel schlechter als „nur Köpfe“ findet (Tabelle im Reiter 1).",
    "Exponentielle Bedienzeit (wie in power-of-d-demo)": "Zehn Kassen, exponentielle Bedienzeit wie in `power-of-d-demo`: die Artikelzahl sagt hier nichts über die Bedienzeit, die Artikelregel ist per Konstruktion gleich „nur Köpfe“.",
}
