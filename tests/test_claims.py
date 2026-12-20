"""Jede Zahl der README und der Knopftexte aus den vorgerechneten Werten neu gebildet.

Die Tabellenzeilen werden aus den Werten zusammengesetzt und müssen wörtlich in der README stehen.
"""

from pathlib import Path

import pytest

import tk_anlage as an
import vab_constants as C
import vab_evaluation as ev

README = " ".join((Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8").split())
BEIDE = (False, True)
NAME = C.BAUART_KURZ
P48 = (4, 8)          # die Zahlen im Hauptteil der README gelten für 4 und 8 Plätze; 1 und 2 Plätze haben einen eigenen Abschnitt
P12 = (1, 2)


@pytest.fixture(scope="module")
def d(vorgerechnet):
    return vorgerechnet


def m(d, bauart, fz, h, still=False, r=0, plaetze=4, fenster="4", feld="ganz"):
    return ev.mittel(ev.beendet(ev.werte(d, bauart, fz, plaetze, still, h, r, fenster, feld)))


def gew(d, bauart, fz, h, still, plaetze=4):
    return ev.gewinn(d, bauart, fz, plaetze, still, h)


def paar(d, bauart, fz, h):
    return " / ".join(ev.vorzeichen(gew(d, bauart, fz, h, s).prozent) for s in BEIDE)


def test_tabelle_gewinn(d):
    for bauart in C.VORAB_BAUARTEN:
        for fz in C.FLOTTEN:
            ohne = " / ".join(ev.komma(m(d, bauart, fz, 0, s)) for s in BEIDE)
            zeile = "| %s, %d | %s | %s |" % (NAME[bauart], fz, ohne, " | ".join(paar(d, bauart, fz, h) for h in C.VORLAEUFE[1:]))
            assert zeile in README, zeile
            assert all(gew(d, bauart, fz, h, s).klasse == "besser" for h in C.VORLAEUFE[1:] for s in BEIDE)


def test_in_allen_einstellungen_deutlich(d):
    gewinne = []
    for bauart in C.VORAB_BAUARTEN:
        for fz in C.FLOTTEN:
            for pl in P48:
                for s in BEIDE:
                    beste = max(C.VORLAEUFE[1:], key=lambda h: m(d, bauart, fz, h, s, plaetze=pl))
                    g = gew(d, bauart, fz, beste, s, pl)
                    assert g.klasse == "besser"
                    gewinne.append(g.prozent)
    assert len(gewinne) == 32
    assert "in allen 32 Einstellungen" in README
    assert "im Mittel %s %%, am wenigsten %s %%, am meisten %s %%" % (
        ev.vorzeichen(sum(gewinne) / 32), ev.vorzeichen(min(gewinne)), ev.vorzeichen(max(gewinne))) in README


def test_viel_fahrzeuge_wenig_gewinn(d):
    """Der Gewinn ist bei wenigen Fahrzeugen größer als bei vielen, nicht umgekehrt."""
    for bauart in C.VORAB_BAUARTEN:
        for h in C.VORLAEUFE[1:]:
            assert gew(d, bauart, 2, h, False).prozent > gew(d, bauart, 6, h, False).prozent
    assert "bei 2 Fahrzeugen je Brücke größer als bei 6" in README


def test_anteil_an_der_brueckengrenze(d):
    g = [ev.mittel(ev.grenze(d, s)) for s in BEIDE]
    for bauart in C.VORAB_BAUARTEN:
        for pl in P48:
            zellen = [ev.komma(100 * ev.mittel([m(d, bauart, fz, h, s, plaetze=pl) / g[s] for fz in C.FLOTTEN for s in (0, 1)]), 0) + " %"
                      for h in C.VORLAEUFE]
            zeile = "| %s, %d Plätze | %s |" % (NAME[bauart], pl, " | ".join(zellen))
            assert zeile in README, zeile
    assert "Brückengrenze (%s / %s Container je Brückenstunde ohne / mit Stillständen, Mittel über die Zufalls-Seeds)" % tuple(ev.komma(x) for x in g) in README


def test_vorlauf_16_bringt_nicht_mehr_als_8(d):
    for bauart in C.VORAB_BAUARTEN:
        for fz in (4, 6):
            v = ev.vergleich(ev.werte(d, bauart, fz, 4, False, 16), ev.werte(d, bauart, fz, 4, False, 8))
            assert v.klasse == "offen", (bauart, fz)
    assert "Bei 4 und 6 Fahrzeugen je Brücke und 4 Plätzen ist Vorlauf 16 nicht erkennbar besser als Vorlauf 8" in README


def test_fahrzeuge_sparen(d):
    for bauart in C.VORAB_BAUARTEN:
        ziel = m(d, bauart, 6, 0)
        treffer = min((fz, h) for fz in (2, 3, 4) for h in C.VORLAEUFE[1:] if m(d, bauart, fz, h) >= C.FAHRZEUGE_GLEICH * ziel)
        assert treffer[0] == 2
        text = "%s: ohne Vorab mit 6 Fahrzeugen je Brücke %s, mit 2 Fahrzeugen und Vorlauf %d %s" % (NAME[bauart], ev.komma(ziel), treffer[1],
                                                                                                    ev.komma(m(d, bauart, 2, treffer[1])))
        assert text in README, text
    # die kleinste Flotte ohne Vorab, die schon reicht: Rahmen 4, Straddle 3; Vorab spart dagegen 2 bzw. 1 Fahrzeug je Brücke
    ohne = {b: min(fz for fz in C.FLOTTEN if m(d, b, fz, 0) >= C.FAHRZEUGE_GLEICH * m(d, b, 6, 0)) for b in C.VORAB_BAUARTEN}
    assert ohne == {an.RAHMEN: 4, an.STRADDLE: 3}
    assert "Ohne Vorab genügen dafür schon 4 Fahrzeuge je Brücke beim Rahmen und 3 beim Straddle" in README
    assert "spart Vorab in diesem Raster beim Rahmen 2 Fahrzeuge je Brücke, beim Straddle 1" in README


def test_fahrzeuge_sparen_in_allen_vier_gruppen(d):
    """Das Sparen (2 Fahrzeuge je Brücke mit Vorab reichen, ohne Vorab nicht) gilt je Bauart und Platzzahl 4 und 8, ohne und mit Stillständen."""
    for bauart in C.VORAB_BAUARTEN:
        for plaetze in P48:
            for still in BEIDE:
                ziel = m(d, bauart, 6, 0, still, plaetze=plaetze)
                assert any(m(d, bauart, 2, h, still, plaetze=plaetze) >= C.FAHRZEUGE_GLEICH * ziel for h in C.VORLAEUFE[1:]), (bauart, plaetze, still)
                assert m(d, bauart, 2, 0, still, plaetze=plaetze) < C.FAHRZEUGE_GLEICH * ziel, (bauart, plaetze, still)


def test_fahrzeuge_sparen_eingeschraenkt(d):
    """Die Einschränkungen im Satz stehen in der README und stimmen: Raster 2/3/4/6, Schwelle eine Setzung, Straddle mit 3 Fahrzeugen knapp darüber."""
    assert C.FLOTTEN == (2, 3, 4, 6) and C.FAHRZEUGE_GLEICH == 0.99
    anteil = 100 * m(d, an.STRADDLE, 3, 0) / m(d, an.STRADDLE, 6, 0)
    assert 99 <= anteil < 99.5 and ev.komma(anteil) == "99,1"
    assert "die Schwelle ist eine Setzung, verglichen sind nur die Flotten 2, 3, 4 und 6" in README
    assert "(dort mit 99,1 % knapp über der Schwelle)" in README


def test_bauarten_ohne_vorab(d):
    for fz, text in ((4, "28,9 / 28,5 / 28,5"), (6, "28,9 / 28,5 / 28,5")):
        zahlen = " / ".join(ev.komma(m(d, b, fz, 0)) for b in C.BAUARTEN)
        assert zahlen == text
    assert "Ohne Vorab liegen die Bauarten bei 4 und 6 Fahrzeugen je Brücke und 4 Plätzen nah beieinander" in README
    assert "mit 4 und mit 6 Fahrzeugen je Brücke 28,9 / 28,5 / 28,5" in README


def test_bauarten_ohne_vorab_abweichung_bei_wenig_fahrzeugen(d):
    """Bei 4 und 6 Fahrzeugen liegen Straddle und ATT 1,5 bis 1,7 % unter dem Rahmen; bei 2 und 3 Fahrzeugen liegt der Straddle 6 bis 8 % darüber
    (4 Plätze, ohne und mit Stillstände)."""
    unter = [100 * (1 - m(d, b, fz, 0, s) / m(d, an.RAHMEN, fz, 0, s)) for b in (an.STRADDLE, an.ATT) for fz in (4, 6) for s in BEIDE]
    assert 1.45 <= min(unter) and max(unter) < 1.75, unter
    assert (ev.komma(min(unter)), ev.komma(max(unter))) == ("1,5", "1,7")
    ueber = [100 * (m(d, an.STRADDLE, fz, 0, s) / m(d, an.RAHMEN, fz, 0, s) - 1) for fz in (2, 3) for s in BEIDE]
    assert 6 <= min(ueber) and max(ueber) < 8, ueber
    assert "Straddle und ATT liegen dabei 1,5 bis 1,7 % unter dem Rahmen (ohne und mit Stillstände)" in README
    assert "Bei 2 und 3 Fahrzeugen je Brücke liegt der Straddle 6 bis 8 % über dem Rahmen" in README


def test_fenster(d):
    for bauart in C.VORAB_BAUARTEN:
        zellen = []
        for w in C.FENSTER[1:]:
            roh = ev.werte(d, bauart, 4, 4, False, 0, 0, w)
            zellen.append("%s (%d)" % ("–" if not ev.beendet(roh) else ev.komma(ev.mittel(ev.beendet(roh))), ev.verklemmt(roh)))
        zeile = "| %s | %s | %s |" % (NAME[bauart], ev.komma(m(d, bauart, 4, 0)), " | ".join(zellen))
        assert zeile in README, zeile
    mit = [ev.komma(m(d, b, 4, 4)) for b in C.VORAB_BAUARTEN]
    assert "mit Vorlauf 4 und Fenster 4 dagegen %s und %s" % tuple(mit) in README


def test_kein_lauf_mit_fenster_4_verklemmt(d):
    gewaehlt = [v for k, v in d["laeufe"].items() if k.split("|")[4] == "4" and int(k.split("|")[2]) in P48]
    assert sum(len(v["ganz"]) for v in gewaehlt) == 336 * 50 == 16_800
    assert sum(ev.verklemmt(v["ganz"]) for v in gewaehlt) == 0
    assert "bei 4 und 8 Plätzen in keinem der 16 800 vorgerechneten Läufe mit Fenster 4" in README
    # und die Reserve ändert daran nichts: ohne Reserve laufen alle durch
    assert all(ev.verklemmt(ev.werte(d, b, f, p, s, h, 0)) == 0 for b in C.VORAB_BAUARTEN for f in C.FLOTTEN for p in P48 for s in BEIDE
               for h in C.VORLAEUFE)


def test_groessere_fenster_verklemmen_auch_rahmen_und_mehr_fahrzeuge(d):
    """Die Einschränkung im Satz „Verklemmte Läufe“: Nur mit Fenster 4 gilt „nur der Straddle mit 2 Fahrzeugen“; ohne Vorab verklemmt bei größerem Fenster mehr."""
    mit_fenster_4 = {(b, f) for b in C.VORAB_BAUARTEN for f in C.FLOTTEN for p in P12 for s in BEIDE for h in C.VORLAEUFE
                     if ev.verklemmt(ev.werte(d, b, f, p, s, h, 0)) > 0}
    assert mit_fenster_4 == {(an.STRADDLE, 2)}
    groesser = {(b, f) for b in C.VORAB_BAUARTEN for f in C.FLOTTEN for w in C.FENSTER_GROESSER for s in BEIDE
                if ev.verklemmt(ev.werte(d, b, f, C.PLAETZE_FENSTER, s, 0, 0, w)) > 0}
    assert (an.RAHMEN, 4) in groesser and (an.RAHMEN, 6) in groesser
    assert {(an.STRADDLE, 3), (an.STRADDLE, 4), (an.STRADDLE, 6)} <= groesser
    assert "Verklemmte Läufe** gibt es mit Auftragsfenster 4 in den vorgerechneten Läufen nur beim Straddle" in README
    assert "Bei größerem Fenster ohne Vorab verklemmen auch Rahmen und Straddle mit mehr Fahrzeugen" in README


def test_reserve_ohne_verklemmung_in_den_vorgerechneten_laeufen(d):
    """Reserve 1 oder 2 (Vorlauf 4 und 8, alle Plätze, Fenster 4): in keinem der vorgerechneten Läufe verklemmt; mehr behauptet der Text nicht."""
    gewaehlt = [v["ganz"] for k, v in d["laeufe"].items() if int(k.split("|")[6]) > 0]
    assert sum(len(v) for v in gewaehlt) == 12_800
    assert sum(ev.verklemmt(v) for v in gewaehlt) == 0
    assert {k.split("|")[4] for k, v in d["laeufe"].items() if int(k.split("|")[6]) > 0} == {C.FENSTER_STANDARD}
    assert "(12 800 vorgerechnete Läufe mit Vorlauf 4 und 8)" in README
    assert "mit Reserve 1 oder 2 war in den vorgerechneten Läufen keiner verklemmt" in README
    assert "verhindert" not in README
    # Reserve mindestens so groß wie die Plätze: Vorab-Aufträge starten nach der Regel nicht (zu sehen am Umschlag: nahe dem ohne Vorab, siehe unten)
    assert "startet nach der Regel kein Vorab-Auftrag" in README


def test_belegung_bei_vier_plaetzen_in_allen_laeufen(d):
    """Bei 4 Plätzen und Vorlauf 4 oder mehr ist die größte Belegung in jedem vorgerechneten Lauf 4 (alle Fahrzeugzahlen, beide Bauarten, mit und ohne Stillstände)."""
    belegt = [x for b in C.VORAB_BAUARTEN for f in C.FLOTTEN for s in BEIDE for h in C.VORLAEUFE if h >= 4
              for x in ev.werte(d, b, f, 4, s, h, 0, C.FENSTER_STANDARD, "belegt")]
    assert len(belegt) == 2 * 4 * 2 * 3 * len(C.MESS_SEEDS) == 2400
    assert all(x == 4 for x in belegt)
    assert "in allen vorgerechneten Läufen 4 von 4 (alle Fahrzeugzahlen, beide Bauarten, ohne und mit Stillstände" in README
    assert "Ob die Plätze das Abflachen verursachen, ist nicht untersucht" in README


def test_reserve(d):
    for bauart in C.VORAB_BAUARTEN:
        zeile = "| %s | %s |" % (NAME[bauart], " | ".join("%s / %s / %s" % tuple(ev.komma(m(d, bauart, 4, h, r=r)) for r in C.RESERVEN) for h in C.RESERVE_MIT_H))
        assert zeile in README, zeile
    kosten = [100 * (1 - m(d, b, f, h, s, r=2) / m(d, b, f, h, s)) for b in C.VORAB_BAUARTEN for f in C.FLOTTEN for h in C.RESERVE_MIT_H for s in BEIDE]
    assert all(k > 0 for k in kosten)
    kosten8 = [100 * (1 - m(d, b, f, h, s, r=2, plaetze=8) / m(d, b, f, h, s, plaetze=8)) for b in C.VORAB_BAUARTEN for f in C.FLOTTEN for h in C.RESERVE_MIT_H
               for s in BEIDE]
    assert ev.komma(sum(kosten8) / len(kosten8)) == "0,1" and "bei 8 Plätzen kostet Reserve 2 kaum Umschlag (im Mittel 0,1 %)" in README
    assert "Reserve 2 kostet in allen %d Einstellungen mit Vorlauf 4 oder 8 und 4 Plätzen Umschlag, im Mittel %s %%" % (
        len(kosten), ev.komma(sum(kosten) / len(kosten))) in README


def test_am_block(d):
    for h in C.VORLAEUFE:
        lag, warten, belegt = (m(d, "RAHMEN", 4, h, feld=f) for f in ("lag", "warten", "belegt"))
        zeile = "| %d | %s %% | %s s | %s |" % (h, ev.komma(100 * lag, 0), ev.komma(warten, 0), ev.komma(belegt))
        assert zeile in README, zeile


def test_stillstaende_kosten_wenig(d):
    """Mit Stillständen liegt der Umschlag etwas niedriger; Vorab hilft trotzdem in jedem Fall."""
    for bauart in C.VORAB_BAUARTEN:
        for fz in C.FLOTTEN:
            assert m(d, bauart, fz, 0, True) < m(d, bauart, fz, 0, False)


def test_preset_hilfen(d):
    h = C.PRESET_HELP
    n = "Mit Vorab"
    assert "%s statt %s Container je Brückenstunde (%s %%)" % (ev.komma(m(d, "RAHMEN", 2, 2)), ev.komma(m(d, "RAHMEN", 2, 0)),
                                                              ev.vorzeichen(gew(d, "RAHMEN", 2, 2, False).prozent)) in h[n]
    assert "%s s statt %s s" % (ev.komma(m(d, "RAHMEN", 2, 2, feld="warten"), 0), ev.komma(m(d, "RAHMEN", 2, 0, feld="warten"), 0)) in h[n]
    n = "Genug Fahrzeuge"
    assert "ohne Vorab %s wie mit 4" % ev.komma(m(d, "RAHMEN", 6, 0)) in h[n] and ev.komma(m(d, "RAHMEN", 6, 0)) == ev.komma(m(d, "RAHMEN", 4, 0))
    assert "Vorlauf 2 schafft im Mittel %s (%s %%)" % (ev.komma(m(d, "RAHMEN", 6, 2)), ev.vorzeichen(gew(d, "RAHMEN", 6, 2, False).prozent)) in h[n]
    assert "%s s statt %s s" % (ev.komma(m(d, "RAHMEN", 6, 2, feld="warten"), 0), ev.komma(m(d, "RAHMEN", 6, 0, feld="warten"), 0)) in h[n]
    n = "Wie weit voraus?"
    assert "Vorlauf 2 schafft im Mittel %s, Vorlauf 8 schafft %s" % (ev.komma(m(d, "RAHMEN", 4, 2)), ev.komma(m(d, "RAHMEN", 4, 8))) in h[n]
    acht = ev.vergleich(ev.werte(d, "RAHMEN", 4, 4, False, 16), ev.werte(d, "RAHMEN", 4, 4, False, 8))
    assert acht.klasse == "offen" and "Vorlauf 16 ist bei 4 Plätzen nicht erkennbar besser (%s; im Mittel %s %% gegen Vorlauf 8)" % (
        ev.komma(m(d, "RAHMEN", 4, 16)), ev.vorzeichen(acht.prozent)) in h[n]
    n = "Größeres Fenster"
    assert "Fenster 4 schafft die Anlage im Mittel %s" % ev.komma(m(d, "STRADDLE", 4, 0)) in h[n]
    assert ev.verklemmt(ev.werte(d, "STRADDLE", 4, 4, False, 0, 0, "8")) == 50 and "in 50 von 50 Läufen" in h[n]
    assert ev.einzellauf(ev.anlage("STRADDLE", 4, 4, False, "8"), C.DEFAULT_SEED, 0).verklemmt


def test_att_hat_nur_h_null(d):
    assert all(k.split("|")[5] == "0" for k in d["laeufe"] if k.startswith(an.ATT + "|"))


def test_verklemmung_bei_einem_platz():
    """Das Beispiel der Verklemmungssuche (README): ohne Reserve bleibt der Lauf stehen, mit Reserve 1 und ohne Vorab nicht."""
    a = ev.anlage(an.STRADDLE, 2, 1, False)
    assert ev.einzellauf(a, 9031, 4, 0).verklemmt
    assert not ev.einzellauf(a, 9031, 4, 1).verklemmt and not ev.einzellauf(a, 9031, 0, 0).verklemmt
    assert "Straddle, 2 Fahrzeuge je Brücke, 1 Platz, Vorlauf 4, Zufalls-Seed 9031" in README


def test_eingeschraenkte_texte_in_readme_und_app():
    """Die nach der unabhängigen Prüfung eingeschränkten Sätze stehen in README und App; die alten, zu starken Fassungen nicht mehr."""
    app = " ".join((Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8").split())
    assert "höchstens 4 Container voraus einem Fahrzeug zugeteilt haben (Auftragsfenster); Vorab-Aufträge des Krans kommen darüber hinaus" in README
    assert "höchstens vier Container voraus einem Fahrzeug zugeteilt haben (**Auftragsfenster**); Vorab-Aufträge des Krans kommen darüber hinaus" in app
    assert "voraus bestellt haben" not in README and "voraus bestellt haben" not in app
    assert "verhindert" not in app
    assert "Mit Reserve 1 oder 2 war in den vorgerechneten Läufen keiner verklemmt" in app
    assert "verklemmt in den vorgerechneten Läufen (Auftragsfenster 4) ohne Reserve nur der Straddle Carrier mit 2 Fahrzeugen je Brücke" in app
    assert "36 000 Läufe; die Dauer hängt stark von Rechner und Auslastung ab und ist hier nicht angegeben" in README
    assert "ohne Befund in den geprüften Läufen (beide Bauarten, Vorlauf 0, 1, 2, 4, 8 und 16; ein Zufalls-Seed, 3 Fahrzeuge je Brücke, 4 Plätze, mit Stillständen, 220 Container" in README


# ------------------------------------------------------------------ 1 und 2 Plätze

def _zeile(d, bauart, fz, pl):
    ohne = " / ".join(ev.komma(m(d, bauart, fz, 0, s, plaetze=pl)) for s in BEIDE)
    zellen = [" / ".join(ev.gewinn_text(gew(d, bauart, fz, h, s, pl)).replace(" %", "") for s in BEIDE) for h in C.VORLAEUFE[1:]]
    return "| %s, %d | %s | %s |" % (NAME[bauart], fz, ohne, " | ".join(zellen))


def test_wenig_plaetze_tabellen(d):
    for pl in P12:
        for bauart in C.VORAB_BAUARTEN:
            for fz in C.FLOTTEN:
                assert _zeile(d, bauart, fz, pl) in README, _zeile(d, bauart, fz, pl)
    assert "2 Plätze:" in README and "1 Platz:" in README


def _beste(d, bauart, fz, s, pl):
    return max(C.VORLAEUFE[1:], key=lambda h: ev.mittel_beendet(ev.werte(d, bauart, fz, pl, s, h, 0)))


def test_wenig_plaetze_befunde(d):
    """Bei 2 Plätzen ist Vorlauf 4 immer der beste und deutlich; bei 1 Platz ist der Gewinn klein und ein großer Vorlauf schadet."""
    zwei = [(b, f, s) for b in C.VORAB_BAUARTEN for f in C.FLOTTEN for s in BEIDE]
    assert len(zwei) == 16
    assert all(_beste(d, b, f, s, 2) == 4 for b, f, s in zwei)
    g = [gew(d, b, f, 4, s, 2) for b, f, s in zwei]
    assert all(v.klasse == "besser" for v in g)
    p = [v.prozent for v in g]
    assert (ev.vorzeichen(sum(p) / 16), ev.vorzeichen(min(p)), ev.vorzeichen(max(p))) == ("+18,7", "+11,3", "+37,5")
    assert "im Mittel +18,7 %, am wenigsten +11,3 %, am meisten +37,5 %" in README

    beste = [_beste(d, b, f, s, 1) for b, f, s in zwei]
    assert sorted(beste) == [1] * 15 + [2]
    v1 = [gew(d, b, f, h, s, 1) for (b, f, s), h in zip(zwei, beste, strict=True)]
    p = [v.prozent for v in v1]
    assert (ev.vorzeichen(sum(p) / 16), ev.vorzeichen(min(p)), ev.vorzeichen(max(p))) == ("+4,6", "+1,9", "+13,0")
    assert sum(v.klasse == "besser" for v in v1) == 12
    assert sorted(v.klasse for v in v1 if v.klasse != "besser") == ["etwas besser", "etwas besser", "unvollständig", "unvollständig"]
    assert all(v.prozent < 2 for v in v1 if v.klasse == "etwas besser") and all(v.verworfen for v in v1 if v.klasse == "unvollständig")
    sechzehn = [ev.vergleich(ev.werte(d, b, f, 1, s, 16), ev.werte(d, b, f, 1, s, 0)) for b, f, s in zwei]
    assert sum(v.prozent < 0 for v in sechzehn) == 13 and sum(v.klasse == "schlechter" for v in sechzehn) == 7
    for text in ("bester Vorlauf ist 1 (in 15 von 16 Einstellungen) oder 2 (in 1), im Mittel +4,6 %, am wenigsten +1,9 %, am meisten +13,0 %",
                 "deutlich besser ist er in 12 von 16", "Vorlauf 16 liegt in 13 von 16 Einstellungen unter dem Umschlag ohne Vorab, in 7 davon deutlich"):
        assert text in README, text


def test_wenig_plaetze_verklemmung_und_reserve(d):
    # verklemmt ist nur Straddle mit 2 Fahrzeugen, ohne Reserve und mit Vorab
    for k, v in d["laeufe"].items():
        bauart, fz, pl, _, fenster, h, r = k.split("|")
        if fenster == "4" and int(pl) in P12 and ev.verklemmt(v["ganz"]):
            assert (bauart, int(fz), int(r)) == (an.STRADDLE, 2, 0) and int(h) > 0, k
    zahl = {pl: sum(ev.verklemmt(ev.werte(d, an.STRADDLE, 2, pl, s, h, 0)) for s in BEIDE for h in C.VORLAEUFE[1:]) for pl in P12}
    assert zahl == {1: 86, 2: 9}
    assert len(BEIDE) * len(C.VORLAEUFE[1:]) * len(C.MESS_SEEDS) == 500
    assert "bei 1 Platz in 86 von 500 Läufen, bei 2 Plätzen in 9 von 500" in README
    # Reserve mindestens so groß wie die Plätze: Vorab fast abgeschaltet
    abstand = [100 * (ev.mittel_beendet(ev.werte(d, b, f, pl, s, h, r)) / ev.mittel_beendet(ev.werte(d, b, f, pl, s, 0, 0)) - 1)
               for pl in P12 for r in (1, 2) if r >= pl for b in C.VORAB_BAUARTEN for f in C.FLOTTEN for s in BEIDE for h in C.RESERVE_MIT_H]
    assert len(abstand) == 96 and (ev.vorzeichen(min(abstand)), ev.vorzeichen(max(abstand))) == ("−0,4", "+1,1")
    assert "in allen 96 Einstellungen mit Vorlauf 4 oder 8 zwischen −0,4 % und +1,1 %" in README
    # 2 Plätze, Reserve 1: Vorab bleibt deutlich besser
    r1 = [ev.vergleich(ev.werte(d, b, f, 2, s, h, 1), ev.werte(d, b, f, 2, s, 0, 0)) for b in C.VORAB_BAUARTEN for f in C.FLOTTEN for s in BEIDE for h in C.RESERVE_MIT_H]
    assert len(r1) == 32 and all(v.klasse == "besser" for v in r1)
    assert (ev.vorzeichen(min(v.prozent for v in r1)), ev.vorzeichen(max(v.prozent for v in r1))) == ("+6,0", "+23,4")
    assert "zwischen +6,0 % und +23,4 %" in README


def test_vergleich_mit_verklemmten_laeufen():
    """Verklemmte Läufe (None) fallen aus der Paarung; ein Ergebnis mit verworfenen Läufen ist nie „deutlich“."""
    v = ev.vergleich([10.0, 12.0, None, 14.0], [5.0, 6.0, 7.0, 7.0])
    assert v.verworfen == 1 and v.klasse == "unvollständig" and not v.deutlich and v.vergleichbar
    assert ev.gewinn_text(v).endswith("*")
    v = ev.vergleich([None, None, 1.0], [1.0, 2.0, 3.0])
    assert not v.vergleichbar and ev.gewinn_text(v) == "–" and v.verworfen == 2
    v = ev.vergleich([10.0, 12.0], [5.0, 6.0])
    assert v.klasse == "besser" and v.verworfen == 0 and not ev.gewinn_text(v).endswith("*")
