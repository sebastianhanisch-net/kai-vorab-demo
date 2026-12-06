"""Presets und Permalink: jeder Preset-Wert liegt im Reglerbereich, jedes Preset hat einen Hilfetext, Unsinn aus der Adresszeile wird begrenzt."""

import vab_constants as C
import vab_presets as pr


def test_jedes_preset_ist_zulaessig_und_erklaert():
    assert list(C.PRESETS) == list(C.PRESET_HELP)
    for name in C.PRESETS:
        for key, wert in pr.preset_werte(name).items():
            assert pr.begrenzt(key, wert) == wert, (name, key)
        assert set(C.PRESETS[name]) <= set(pr.SETTING_SPECS), name
        assert C.PRESET_HELP[name], name


def test_das_erste_preset_ist_der_standard():
    erstes = next(iter(C.PRESETS))
    assert pr.preset_werte(erstes) == {k: s.default for k, s in pr.SETTING_SPECS.items()}


def test_presets_sind_verschieden():
    werte = [tuple(sorted(pr.preset_werte(n).items())) for n in C.PRESETS]
    assert len(set(werte)) == len(werte)


def test_begrenzen():
    assert pr.begrenzt("fahrzeuge", 5) is None
    assert pr.begrenzt("plaetze", 5) is None
    assert pr.begrenzt("vorab_a", 3) is None
    assert pr.begrenzt("fenster", "5") is None
    assert pr.begrenzt("bauart", "XY") is None
    assert pr.begrenzt("seed", -3) == 0
    assert pr.begrenzt("seed", 10**9) == C.SEED_MAX
    assert pr.begrenzt("vorab_a", 16) == 16


def test_ein_preset_mit_vorgerechneten_werten():
    """Jedes Preset liegt im vorgerechneten Raster, sonst zeigte die Seite für das Beispiel keine Mittel."""
    for name, werte in C.PRESETS.items():
        w = pr.preset_werte(name)
        assert w["reserve"] == 0 and w["plaetze"] in C.PLAETZE, name
        if w["fenster"] != C.FENSTER_STANDARD:
            assert w["plaetze"] == C.PLAETZE_FENSTER and w["vorab_a"] == 0 and w["vorab_b"] == 0, name
