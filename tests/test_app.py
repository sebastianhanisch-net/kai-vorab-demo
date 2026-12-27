"""Die ganze Seite mit Streamlits AppTest: jeder Preset-Knopf, jede Auswahl, gleicher Vorlauf, Adresszeile."""

import os

from streamlit.testing.v1 import AppTest

import vab_constants as C

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _ohne_fehler(at):
    assert not at.exception, [str(e) for e in at.exception]


def _zahl(at, name):
    return len([m for m in at.metric if m.label == name])


def test_start_zeigt_zwei_laeufe_und_alle_abschnitte():
    at = _fresh_app()
    assert _zahl(at, "Umschlag je Brückenstunde") == 2
    ueberschriften = [s.value for s in at.subheader]
    assert len([u for u in ueberschriften if u.startswith("🔬")]) == 6
    assert any(u.startswith("🚧") for u in ueberschriften)


def test_jeder_knopf():
    for index, label in enumerate([b.label for b in _fresh_app().button]):
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_jede_auswahl_der_seitenleiste():
    at = _fresh_app()
    for bauart in C.BAUARTEN:
        at.sidebar.radio(key="bauart").set_value(bauart).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    at.sidebar.radio(key="bauart").set_value("STRADDLE").run(timeout=TIMEOUT)
    for h in C.VORLAEUFE:
        at.sidebar.select_slider(key="vorab_a").set_value(h).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    for fz in C.FLOTTEN:
        at.sidebar.select_slider(key="fahrzeuge").set_value(fz).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    for pl in C.PLAETZE:
        at.sidebar.radio(key="plaetze").set_value(pl).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    at.sidebar.toggle(key="stillstand").set_value(True).run(timeout=TIMEOUT)
    _ohne_fehler(at)
    for r in C.RESERVEN:
        at.sidebar.select_slider(key="reserve").set_value(r).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    for w in C.FENSTER:
        at.sidebar.select_slider(key="fenster").set_value(w).run(timeout=TIMEOUT)
        _ohne_fehler(at)


def test_gleicher_vorlauf_zeigt_ein_ergebnis_und_keinen_vergleich():
    at = _fresh_app()
    at.sidebar.select_slider(key="vorab_b").set_value(2).run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert _zahl(at, "Umschlag je Brückenstunde") == 1
    assert not [r for r in at.radio if r.key == "draufsicht_lauf"]


def test_att_hat_kein_vorab():
    at = _fresh_app()
    at.sidebar.radio(key="bauart").set_value("ATT").run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert _zahl(at, "Umschlag je Brückenstunde") == 1
    assert any("kein Vorab-Auslagern" in i.value for i in at.info)


def test_draufsicht_umschalten():
    at = _fresh_app()
    at.radio(key="draufsicht_lauf").set_value(0).run(timeout=TIMEOUT)
    _ohne_fehler(at)


def test_adresszeile_setzt_die_regler_und_wird_begrenzt():
    at = AppTest.from_file(APP_PATH)
    for k, v in {"bauart": "STRADDLE", "fz": "5", "plaetze": "8", "still": "1", "a": "8", "b": "4", "r": "1", "w": "6", "seed": "7"}.items():
        at.query_params[k] = v
    at.run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert at.sidebar.radio(key="bauart").value == "STRADDLE"
    assert at.sidebar.select_slider(key="fahrzeuge").value == 2          # 5 ist keine Auswahl: Standard
    assert at.sidebar.radio(key="plaetze").value == 8
    assert at.sidebar.toggle(key="stillstand").value is True
    assert at.sidebar.select_slider(key="vorab_a").value == 8
    assert at.sidebar.select_slider(key="vorab_b").value == 4
    assert at.sidebar.select_slider(key="reserve").value == 1
    assert at.sidebar.select_slider(key="fenster").value == "6"
    assert at.sidebar.number_input(key="seed").value == 7


def test_lesehilfe_steht_nur_einmal():
    """Die Lesehilfe (Einleitungssatz und Symboltabelle) kommt aus dem erzeugten Block; im Formelteil steht sie nicht noch einmal."""
    at = _fresh_app()
    formeln = next(e for e in at.expander if e.label == "📐 Mathematische Formulierung")
    assert sum(m.value.count("**Lesehilfe.**") for m in at.markdown) == 1
    assert sum(m.value.count("| Symbol | Bedeutung |") for m in formeln.markdown) == 1
