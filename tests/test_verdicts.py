"""Urteils-Texte an handgesetzten Werten: Schwellen, Art und jede Zahl im Text."""

from types import SimpleNamespace

import vab_constants as C
import vab_evaluation as ev


def v(prozent, klasse, se=0.1):
    return ev.Vergleich(prozent, se, klasse)


def lauf(ganz, verklemmt=False, stand_ms=0):
    return SimpleNamespace(verklemmt=verklemmt, stand_ms=stand_ms, werte=None if verklemmt else {"ganz": ganz})


def test_einzel():
    assert ev.verdict_einzel("X", lauf(23.0), "Y", lauf(22.0))[1].startswith("In diesem einen Lauf schafft „X“ 1,0 Container")
    assert "„Y“ 1,5 Container je Brückenstunde mehr als „X“" in ev.verdict_einzel("X", lauf(21.0), "Y", lauf(22.5))[1]
    assert "gleichauf" in ev.verdict_einzel("X", lauf(22.01), "Y", lauf(22.0))[1]
    art, text = ev.verdict_einzel("X", lauf(0, True, 9_000_000), "Y", lauf(22.0))
    assert art == "error" and "„X“ ist in diesem Lauf verklemmt: Nach 2,5 h" in text
    assert ev.verdict_einzel("X", lauf(22.0), "Y", lauf(0, True, 3_600_000))[0] == "error"
    assert "22,0 Container" in ev.verdict_einzel("X", lauf(22.0), None, None)[1]


def test_paar():
    gleich = [30.0] * 4
    art, text = ev.verdict_paar("X", "Y", [31.0, 32.0, 31.0, 32.0], gleich)
    assert art == "success" and "„X“ liegt deutlich vor „Y“: +5,0 % (Standardfehler 1,0 Prozentpunkte)." in text and "4 Läufe" in text
    art, text = ev.verdict_paar("X", "Y", [29.0, 28.0, 29.0, 28.0], gleich)
    assert art == "warning" and "„Y“ liegt deutlich vor „X“: „X“ kommt auf −5,0 %" in text
    art, text = ev.verdict_paar("X", "Y", [30.3, 30.4, 30.3, 30.4], gleich)
    assert art == "info" and "„X“ liegt knapp vor „Y“" in text and "weniger als 2 %" in text
    art, text = ev.verdict_paar("X", "Y", [34.0, 26.0, 34.0, 26.0 + 0.4], gleich)
    assert art == "info" and "kein Unterschied zu erkennen" in text
    art, text = ev.verdict_paar("X", "Y", gleich, gleich)
    assert art == "info" and text == "In allen 4 Läufen ergeben „X“ und „Y“ denselben Umschlag."
    art, text = ev.verdict_paar("X", "Y", [None, 30.0, 30.0, 30.0], gleich)
    assert art == "warning" and "verklemmt sind „X“ in 1 von 4 Läufen" in text
    art, text = ev.verdict_paar("X", "Y", [None, 30.0, None, 30.0], [None, 30.0, 30.0, 30.0])
    assert art == "warning" and "„X“ in 2 von 4 und „Y“ in 1 von 4" in text


def test_vorab():
    je = {(b, f): v(20.0 + f, "besser") for b in C.VORAB_BAUARTEN for f in C.FLOTTEN}
    art, text = ev.verdict_vorab(je, 2)
    assert art == "success" and "Mit Vorlauf 2 liegt der Umschlag in allen 8 Kombinationen" in text and "zwischen +22,0 und +26,0 %" in text
    je[("RAHMEN", 6)] = v(0.5, "etwas besser")
    art, text = ev.verdict_vorab(je, 2)
    assert art == "info" and "in 7 von 8 Kombinationen" in text and "zwischen +0,5 und +26,0 %" in text


def test_fahrzeuge():
    je = {"RAHMEN": (30.0, {(2, 0): 25.0, (2, 2): 29.8, (3, 2): 31.0, (6, 0): 30.0}), "STRADDLE": (30.0, {(2, 2): 27.0, (3, 4): 28.0})}
    art, text = ev.verdict_fahrzeuge(je)
    assert art == "success"
    assert "Rahmen: schon 2 Fahrzeuge je Brücke mit Vorlauf 2 erreichen (29,8), was ohne Vorab erst 6 schaffen (Vergleich mit 6 Fahrzeugen)" in text
    assert "Straddle: keine kleinere Flotte erreicht mit Vorab, was 6 Fahrzeuge je Brücke ohne Vorab schaffen" in text and "mindestens 99 %" in text
    je["RAHMEN"][1][(4, 0)] = 29.9
    assert "was ohne Vorab erst 4 schaffen" in ev.verdict_fahrzeuge(je)[1]
    assert ev.verdict_fahrzeuge({"RAHMEN": je["STRADDLE"]})[0] == "info"
    # Vorab spart nichts, wenn schon ohne Vorab dieselbe Flotte reicht
    gleich = {"RAHMEN": (30.0, {(4, 0): 29.9, (4, 1): 31.0, (6, 0): 30.0})}
    art, text = ev.verdict_fahrzeuge(gleich)
    assert art == "info" and "schon" not in text and "keine kleinere Flotte erreicht mit Vorab, was 4 Fahrzeuge je Brücke ohne Vorab schaffen" in text
    # kein Lauf beendet: kein Vergleichswert
    assert "kein Vergleichswert" in ev.verdict_fahrzeuge({"RAHMEN": (None, {(2, 2): 20.0})})[1]


def test_grammatik_und_none():
    assert ev.plaetze_text(1) == "1 Übergabeplatz" and ev.plaetze_text(2) == "2 Übergabeplätze"
    assert ev.plaetze_text(1, dativ=True) == "1 Übergabeplatz" and ev.plaetze_text(8, dativ=True) == "8 Übergabeplätzen"
    assert ev.kombinationen(1) == "1 Kombination" and ev.kombinationen(3) == "3 Kombinationen"
    v = ev.Vergleich(5.0, 1.0, "unvollständig", 2)
    je = {("RAHMEN", 2): v, ("RAHMEN", 3): ev.Vergleich(20.0, 1.0, "besser")}
    art, text = ev.verdict_vorab(je, 4)
    assert art == "info" and "in 1 von 2 Kombinationen" in text and "Mindestens ein Lauf ist verklemmt in 1 Kombination" in text
    leer = {("RAHMEN", 2): ev.Vergleich(float("nan"), float("nan"), "unvollständig", 50)}
    assert ev.verdict_vorab(leer, 4)[0] == "warning"
    assert "zu wenige" in ev.verdict_grenze({"RAHMEN": ({0: None, 4: 30.0}, 40.0)})[1]


def test_grenze():
    je = {"RAHMEN": ({0: 25.0, 4: 33.0, 8: 34.0}, 40.0), "STRADDLE": ({0: 25.0, 2: 30.0}, 40.0)}
    art, text = ev.verdict_grenze(je)
    assert art == "info"
    assert "Rahmen: Vorlauf 8 erreicht im Mittel über die Fahrzeugzahlen 34,0 Container je Brückenstunde, 85 % der Brückengrenze 40,0; gegen Vorlauf 4 sind das +3,0 %" in text
    assert "Straddle: Vorlauf 2 erreicht im Mittel über die Fahrzeugzahlen 30,0" in text and "gegen Vorlauf 0 sind das +20,0 %" in text and text.endswith(".")


def test_fenster():
    assert ev.verdict_fenster({"a": (30.0, 0)}, 50) == ("info", "In keiner Zeile ist ein Lauf verklemmt.")
    art, text = ev.verdict_fenster({"a": (30.0, 0), "b": (None, 50), "c": (28.0, 7)}, 50)
    assert art == "warning" and "„b“ in 50 von 50 und „c“ in 7 von 50" in text and "„a“" not in text


def test_reserve():
    je = {(4, 0): (30.0, 0), (4, 1): (29.7, 0), (4, 2): (29.0, 0), (8, 0): (30.0, 0), (8, 1): (29.4, 0)}
    art, text = ev.verdict_reserve(je, 50)
    assert art == "info" and text.startswith("Ohne Reserve sind in keinem der 50 Läufe je Fall Läufe verklemmt.")
    assert "Bei Vorlauf 4 liegt Reserve 1 im Mittel −1,0 % gegenüber Reserve 0." in text
    assert "Bei Vorlauf 8 liegt Reserve 1 im Mittel −2,0 % gegenüber Reserve 0." in text
    je[(4, 0)] = (None, 3)
    art, text = ev.verdict_reserve(je, 50)
    assert art == "warning" and text.startswith("Verklemmt sind 3 Läufe.")


def test_alle():
    je = {("RAHMEN", 2): v(30.0, "besser"), ("RAHMEN", 3): v(0.4, "etwas besser")}
    art, text = ev.verdict_alle(je, 2)
    assert art == "info" and "Vorlauf 2 ist in 1 von 2 Kombinationen deutlich besser als ohne Vorab." in text
    assert ev.verdict_alle({("RAHMEN", 2): v(30.0, "besser")}, 4)[0] == "success"


def test_aufzaehlung_und_vorlauftext():
    assert ev.aufzaehlung(["a"]) == "a" and ev.aufzaehlung(["a", "b"]) == "a und b" and ev.aufzaehlung(["a", "b", "c"]) == "a, b und c"
    assert ev.vorlauf_text(0) == "ohne Vorab" and ev.vorlauf_text(4) == "Vorlauf 4"
