"""Kennzahlen und Vergleiche an von Hand nachrechenbaren Fällen."""

import math

import pytest

import tk_anlage as an
import tk_masse as tm
import ts_sim
import vab_constants as C
import vab_evaluation as ev

H = 3_600_000


def test_hauptmass_zaehlt_bis_zur_letzten_bruecke():
    je = [[H, 2 * H], [H, 4 * H], [H, 3 * H]]
    assert ev.umschlag_ganz(je, 2) == pytest.approx(2 / 4)


def test_anlage_zaehlt_den_pool_aus_drei_bruecken():
    a = ev.anlage(an.RAHMEN, 4, 8, True, "6")
    assert (a.n_bruecken, a.n_fahrzeuge, a.plaetze_block, a.stillstand, a.fenster, a.n_container, a.betrieb) == (3, 12, 8, True, 6, 500, an.LADEN)
    assert ev.anlage(an.RAHMEN, 2, 4, False, "ohne").fenster is None


def test_vorlauf_beim_att_ist_null():
    assert ev.vorlauf_zulaessig(an.ATT, 8) == 0 and ev.vorlauf_zulaessig(an.RAHMEN, 8) == 8


def test_block_kennzahlen_von_hand():
    a = an.Anlage(n_fahrzeuge=6, variante=an.RAHMEN)
    nb, aufnehmen = a.n_bruecken, a.fz_aufnehmen_ms
    saetze = [
        ("zuteilung", 0, 0, 0, 0), ("platz_ein", 1000, 0, 0, 0), ("ankunft", 5000, 0, nb), ("platz_aus", 5000 + aufnehmen, 0, 0, 0),
        ("zuteilung", 30_000, 1, 1, 0), ("ankunft", 40_000, 1, nb), ("platz_ein", 45_000, 0, 1, 0), ("platz_ein", 46_000, 0, 2, 0),
        ("platz_aus", 70_000, 0, 1, 0),
    ]
    k = ev.block_kennzahlen(saetze, a)
    # Container 0 lag schon da und wurde sofort aufgenommen; Container 1 kam 5 s nach dem Fahrzeug und wurde 30 s nach dessen Ankunft gehoben
    assert k["lag"] == pytest.approx(0.5)
    assert k["warten"] == pytest.approx(((70_000 - aufnehmen - 40_000) / 1000) / 2)
    assert k["belegt"] == 2                                     # Container 1 und 2 liegen gleichzeitig, Container 0 ist da schon fort


def test_block_kennzahlen_ohne_ankunft_am_block():
    assert ev.block_kennzahlen([("zuteilung", 0, 0, 0, 0)], an.Anlage(n_fahrzeuge=6, variante=an.RAHMEN)) == {"lag": 0.0, "warten": 0.0, "belegt": 0}


def test_vergleich_klassen():
    basis = [100.0, 100.0, 100.0, 100.0]
    assert ev.vergleich([103.0, 103.0, 103.0, 103.0], basis).klasse == "besser"
    assert ev.vergleich([97.0, 97.0, 97.0, 97.0], basis).klasse == "schlechter"
    assert ev.vergleich([101.0, 101.0, 101.0, 101.0], basis).klasse == "etwas besser"
    assert ev.vergleich([99.0, 99.0, 99.0, 99.0], basis).klasse == "etwas schlechter"
    assert ev.vergleich(basis, basis).klasse == "offen"
    # Mittel +3 %, aber so stark schwankend, dass es unter zwei Standardfehlern bleibt
    assert ev.vergleich([120.0, 86.0, 120.0, 86.0], basis).klasse == "offen"


def test_vergleich_zahlen():
    v = ev.vergleich([11.0, 13.0], [10.0, 10.0])
    assert v.prozent == pytest.approx(20.0)
    assert v.se == pytest.approx(100 * math.sqrt(2 / 1 / 2) / 10)


def test_vorab_null_ist_der_kern():
    """Vorlauf 0 und Reserve beliebig: derselbe Lauf wie im Kern, Satz für Satz (Reserve ohne Vorab hat keine Wirkung)."""
    for bauart in C.VORAB_BAUARTEN:
        a = ev.anlage(bauart, 2, 4, True, n_container=150)
        kern = ts_sim.laufe(a, 7, protokoll=True)
        for r in (0, 2):
            neu = ev.einzellauf(a, 7, 0, r)
            assert neu.saetze == kern.saetze and neu.fertigzeiten == tm.zeiten_je_bruecke(kern.fertig, a.n_bruecken)


def test_vorzeichen():
    assert ev.vorzeichen(5.25) == "+5,2"
    assert ev.vorzeichen(-0.31) == "−0,3"
    assert ev.vorzeichen(0.04) == "±0,0"
    assert ev.vorzeichen(-0.04) == "±0,0"
    assert ev.komma(12.345) == "12,3" and ev.komma(0.987, 0) == "1"


def test_schluessel_und_zugriff():
    assert ev.schluessel("RAHMEN", 2, 4, False) == "RAHMEN|2|4|0|4|0|0"
    assert ev.schluessel("STRADDLE", 6, 8, True, 4, 2, "ohne") == "STRADDLE|6|8|1|ohne|4|2"
    daten = {"laeufe": {"RAHMEN|2|4|0|4|2|0": {"ganz": [1.0, None]}}}
    assert ev.vorhanden(daten, "RAHMEN", 2, 4, False, 2) and not ev.vorhanden(daten, "RAHMEN", 2, 4, False, 4)
    assert ev.werte(daten, "RAHMEN", 2, 4, False, 2) == [1.0, None]
    assert ev.beendet([1.0, None, 3.0]) == [1.0, 3.0] and ev.verklemmt([1.0, None, None]) == 2 and ev.mittel([1.0, 3.0]) == 2.0


def test_att_ohne_rahmen_hat_nie_einen_container_vor_dem_fahrzeug():
    """Beim ATT liegt nichts vorab am Block: Anteil 0; Wartezeit zählt bis der Kran den Container aufgesetzt hat; belegt sind Plätze mit einem ATT."""
    lauf = ev.einzellauf(ev.anlage(an.ATT, 3, 4, False, n_container=100), 31, 0)
    assert lauf.werte["lag"] == 0.0 and lauf.werte["warten"] > 0 and 1 <= lauf.werte["belegt"] <= 4
