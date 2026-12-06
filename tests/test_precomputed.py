"""Vorgerechnete Werte: vollständig, in sich stimmig, und eine Auswahl wird neu gerechnet."""

import math

import pytest

import generate_precomputed as gen
import tk_anlage as an
import vab_constants as C
import vab_evaluation as ev


def test_raster_ist_vollstaendig(vorgerechnet):
    erwartet = {ev.schluessel(b, fz, pl, s, h, r, w) for b, fz, pl, s, h, r, w in gen.auftraege()}
    assert len(erwartet) == len(gen.auftraege()) == 720
    assert set(vorgerechnet["laeufe"]) == erwartet
    assert vorgerechnet["seeds"] == list(C.MESS_SEEDS) and len(C.MESS_SEEDS) == 50
    for name, felder in vorgerechnet["laeufe"].items():
        assert set(felder) == set(ev.FELDER), name
        assert all(len(felder[f]) == 50 for f in ev.FELDER), name
        for i in range(50):
            ende = felder["ganz"][i] is None
            assert all((felder[f][i] is None) == ende for f in ev.FELDER), (name, i)   # verklemmt: überall None
        assert all(0 < x < 100 for x in ev.beendet(felder["ganz"])), name
        assert all(0 <= x <= 1 for x in ev.beendet(felder["lag"])), name
        assert all(x >= 0 for x in ev.beendet(felder["warten"])), name
        assert all(1 <= x <= int(name.split("|")[2]) for x in ev.beendet(felder["belegt"])), name


def test_grenze(vorgerechnet):
    for still in (False, True):
        g = ev.grenze(vorgerechnet, still)
        assert len(g) == 50 and all(x > 0 for x in g)
    # kein Lauf ist schneller als die Brückengrenze desselben Zufalls-Seeds
    for name, felder in vorgerechnet["laeufe"].items():
        g = ev.grenze(vorgerechnet, name.split("|")[3] == "1")
        assert all(x <= y + 1e-9 for x, y in zip(felder["ganz"], g) if x is not None), name


def test_att_und_h0_haben_keinen_vorab_lauf(vorgerechnet):
    """Ohne Vorab liegt jeder Container erst nach der Zuteilung am Block; Reserve ist dort wirkungslos und nicht vorgerechnet."""
    for name in vorgerechnet["laeufe"]:
        bauart, _, _, _, _, h, r = name.split("|")
        assert not (int(h) == 0 and int(r) > 0), name
        assert bauart in C.BAUARTEN


def _pruefe(auftrag, erwartet: dict, index):
    neu = gen.rechne(auftrag, seeds=[C.MESS_SEEDS[i] for i in index])
    for feld, werte in neu.items():
        for i, x in zip(index, werte, strict=True):
            e = erwartet[feld][i]
            assert (x is None) == (e is None), (auftrag, feld, i)
            if x is not None:
                assert math.isclose(x, e, rel_tol=1e-9, abs_tol=2e-3), (auftrag, feld, i)


@pytest.mark.parametrize("auftrag", [
    (an.RAHMEN, 2, 4, False, 0, 0, "4"), (an.RAHMEN, 2, 4, True, 2, 0, "4"), (an.RAHMEN, 6, 8, False, 16, 0, "4"),
    (an.STRADDLE, 3, 4, False, 4, 1, "4"), (an.STRADDLE, 4, 8, True, 8, 2, "4"), (an.STRADDLE, 2, 4, False, 1, 0, "4"),
    (an.STRADDLE, 2, 1, False, 8, 0, "4"), (an.RAHMEN, 4, 2, True, 4, 1, "4"), (an.ATT, 4, 1, False, 0, 0, "4"),
    (an.ATT, 4, 4, False, 0, 0, "4"), (an.RAHMEN, 4, 4, False, 0, 0, "ohne"), (an.STRADDLE, 6, 4, True, 0, 0, "8"),
])
def test_stichprobe_neu_gerechnet(vorgerechnet, auftrag):
    bauart, fz, pl, still, h, r, fenster = auftrag
    erwartet = vorgerechnet["laeufe"][ev.schluessel(bauart, fz, pl, still, h, r, fenster)]
    _pruefe(auftrag, erwartet, (0, 49))


def test_brueckengrenze_neu_gerechnet(vorgerechnet):
    for still in (False, True):
        a = ev.anlage(an.RAHMEN, 2, 4, still)
        for i in (0, 49):
            assert ev.grenze_ganz(a, C.MESS_SEEDS[i]) == pytest.approx(ev.grenze(vorgerechnet, still)[i])
