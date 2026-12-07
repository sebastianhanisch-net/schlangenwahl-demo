"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, Permalink (Begrenzen, Einrasten)."""

import slw_constants as C
import slw_evaluation as ev
import slw_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_control_ranges():
    for preset in C.PRESETS.values():
        assert preset["model"] in C.MODELS and C.C_MIN <= preset["c"] <= C.C_MAX
        assert preset["rho"] in C.RHOS and 0 <= preset["seed"] <= C.SEED_MAX


def test_default_preset_is_the_first_and_equals_the_default_settings():
    name = next(iter(C.PRESETS))
    assert "Voreinstellung" in name
    assert ev.Settings(**C.PRESETS[name]) == ev.Settings()
    assert C.PRESETS[name]["c"] == 6                       # Plan, Block „Entschieden“: Voreinstellung c = 6
    assert C.PRESETS["Filiale mit 10 Kassen"]["c"] == 10   # zweites Preset c = 10


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_snap_begrenzt_zahlen_und_rastet_auswahlen_ein():
    spec = P.SETTING_SPECS
    assert P.snap(spec["c_slider"], 99) == C.C_MAX and P.snap(spec["c_slider"], -3) == C.C_MIN
    assert P.snap(spec["rho_select"], 0.93) == 0.95 and P.snap(spec["rho_select"], 0.85) in (0.8, 0.9)
    assert P.snap(spec["model_select"], "ln99") == C.DEFAULT_MODEL and P.snap(spec["model_select"], "exp") == "exp"
    assert P.snap(spec["seed_input"], C.SEED_MAX + 5) == C.SEED_MAX


def test_defaults_are_valid_options():
    for key, spec in P.SETTING_SPECS.items():
        if spec.options is not None:
            assert spec.default in spec.options, key
        if spec.lo is not None:
            assert spec.lo <= spec.default <= spec.hi, key
