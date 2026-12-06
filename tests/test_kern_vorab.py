"""Tests des Bausteins Vorab-Auslagern (ts_vorab.py, VORAB.md).

Aufruf:  python -B -m pytest -p no:cacheprovider test_ts_vorab.py
Die Tests stehen in der Quelle (kern_simpy/tests) und in jeder Demo, die den Baustein benutzt (tests/test_kern_vorab.py).
"""

import itertools
import pathlib
import sys
from math import floor, sqrt

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402
import ts_sim  # noqa: E402  (setzt in der Quelle den Suchpfad auf die tk_-Module)
import ts_vorab  # noqa: E402

import tk_anlage as an  # noqa: E402
import tk_pruefer  # noqa: E402
import tk_regeln as rg  # noqa: E402

VARIANTEN = ("RAHMEN", "STRADDLE")


def anlage(variante="RAHMEN", fz=3, plaetze=4, still=False, nc=60, **kw):
    return an.Anlage(n_fahrzeuge=3 * fz, variante=variante, betrieb="laden", stillstand=still, plaetze_block=plaetze, n_container=nc, **kw)


# ------------------------------------------------------------------ h = 0 ist der Kern

@pytest.mark.parametrize("variante", VARIANTEN)
@pytest.mark.parametrize("fz, plaetze, still", [(2, 4, False), (3, 8, True), (6, 4, False), (4, 2, True)])
def test_ohne_vorlauf_ist_der_kern(variante, fz, plaetze, still):
    a = anlage(variante, fz, plaetze, still)
    for seed in (5000, 5001):
        alt = ts_sim.laufe(a, seed, rg.Einfach(), protokoll=True)
        neu = ts_vorab.laufe(a, seed, vorab=0, protokoll=True)
        for name in ("fertig", "zuteilungen", "kranstarts", "saetze", "ende", "verklemmt"):
            assert getattr(neu, name) == getattr(alt, name), name


def test_ohne_vorlauf_geht_auch_att_und_loeschen():
    for a in (an.Anlage(n_fahrzeuge=9, variante="ATT", betrieb="laden", n_container=30), an.Anlage(n_fahrzeuge=9, betrieb="loeschen", n_container=30)):
        assert ts_vorab.laufe(a, 1).fertig == ts_sim.laufe(a, 1).fertig


def test_vorab_nur_beim_laden_mit_rahmen_oder_straddle():
    with pytest.raises(ValueError):
        ts_vorab.laufe(an.Anlage(n_fahrzeuge=9, variante="ATT", betrieb="laden", n_container=30), 1, vorab=2)
    with pytest.raises(ValueError):
        ts_vorab.laufe(an.Anlage(n_fahrzeuge=9, variante="RAHMEN", betrieb="loeschen", n_container=30), 1, vorab=2)
    with pytest.raises(ValueError):
        ts_vorab.laufe(anlage(), 1, vorab=-1)


# ------------------------------------------------------------------ Zähler am Protokoll, unabhängig vom Ablauf

def pruefe_protokoll(a, erg, reserve):
    """Liest nur Sätze und Ausgabelisten; liefert die Verletzungen."""
    nb, nc = a.n_bruecken, a.n_container
    lag, aufgenommen = {}, {}
    belegt = [0] * a.n_bloecke
    zuteil = {}
    fehler = []
    for i, s in enumerate(erg.saetze):
        art, zeit = s[0], s[1]
        if art == "zuteilung":
            zuteil[(s[3], s[4])] = i
        elif art == "kran_a":
            j, b, k = s[2], s[3], s[4]
            frei = a.plaetze_block - belegt[j]
            if (b, k) not in zuteil and frei - reserve <= 0:
                fehler.append(("Vorab-Auftrag ohne mehr als r freie Plätze", j, b, k, zeit))
            if (b, k) in zuteil and frei <= 0:
                fehler.append(("Auftrag ohne freien Platz", j, b, k, zeit))
        elif art == "platz_ein":
            j, b, k = s[2], s[3], s[4]
            belegt[j] += 1
            if belegt[j] > a.plaetze_block:
                fehler.append(("Platz überbelegt", j, zeit))
            if (b, k) in lag:
                fehler.append(("doppelt ausgelagert", b, k))
            lag[(b, k)] = zeit
        elif art == "platz_aus":
            j, b, k = s[2], s[3], s[4]
            belegt[j] -= 1
            if (b, k) not in lag or lag[(b, k)] > zeit:
                fehler.append(("aufgenommen vor dem Auslagern", b, k))
            if (b, k) in aufgenommen:
                fehler.append(("doppelt aufgenommen", b, k))
            aufgenommen[(b, k)] = zeit
    if len(lag) != nb * nc or len(aufgenommen) != nb * nc:
        fehler.append(("Zahl ausgelagert/aufgenommen", len(lag), len(aufgenommen), nb * nc))
    # Vorrang: Beginnt ein Auftrag, dessen Container noch nicht zugeteilt ist, wartet auf dem Block kein zugeteilter, noch nicht begonnener Auftrag
    beginn, block_von = {}, {}
    for i, s in enumerate(erg.saetze):
        if s[0] == "kran_a":
            beginn[(s[3], s[4])] = i
            block_von[(s[3], s[4])] = s[2]
    for (b, k), i in beginn.items():
        if (b, k) in zuteil and zuteil[(b, k)] < i:
            continue
        for (b2, k2), i2 in beginn.items():
            if block_von[(b2, k2)] == block_von[(b, k)] and (b2, k2) in zuteil and zuteil[(b2, k2)] < i < i2:
                fehler.append(("Vorrang verletzt", block_von[(b, k)], (b, k), (b2, k2)))
    return fehler


@pytest.mark.parametrize("variante", VARIANTEN)
@pytest.mark.parametrize("fz, plaetze, still", [(2, 4, False), (4, 8, True), (6, 2, False)])
@pytest.mark.parametrize("h, r", [(1, 0), (2, 1), (4, 0), (4, 2), (16, 0)])
def test_zaehler_und_pruefer(variante, fz, plaetze, still, h, r):
    a = anlage(variante, fz, plaetze, still)
    erg = ts_vorab.laufe(a, 5000, vorab=h, reserve=r, protokoll=True)
    assert not erg.verklemmt
    assert pruefe_protokoll(a, erg, r) == []
    assert tk_pruefer.pruefe(erg.kopf, erg.saetze) == []


def test_vorab_verklemmt_auch_unter_druck_nicht():
    # wenig Plätze, großer Vorlauf, keine Reserve
    for variante, plaetze, h in itertools.product(VARIANTEN, (1, 2), (8, 32)):
        for seed in (9000, 9001):
            erg = ts_vorab.laufe(anlage(variante, 3, plaetze, nc=80), seed, vorab=h, reserve=0)
            assert not erg.verklemmt, (variante, plaetze, h, seed)


def test_vorab_bringt_container_frueher_an_den_block():
    a = anlage("RAHMEN", 2, 4)
    alt = ts_vorab.laufe(a, 5000, vorab=0).ende
    neu = ts_vorab.laufe(a, 5000, vorab=4).ende
    assert neu < alt


def test_kranzeit_null_dann_aendert_vorab_nichts():
    a = anlage("RAHMEN", 4, 4, kranzeit_null=True)
    enden = {ts_vorab.laufe(a, 5000, vorab=h).fertig[-1][0] for h in (0, 1, 4)}
    assert len(enden) == 1


# ------------------------------------------------------------------ Handfall mit eigenen Formeln (KERN.md Abschnitt 2)

def runde(s):
    return int(floor(s * 1000.0 + 0.5))


def zeit(d, v, a):
    if d <= 0:
        return 0.0
    return d / v + v / a if d >= v * v / a else 2.0 * sqrt(d / a)


def handfall_erwartet(variante, h, n):
    """Eine Brücke, ein Block, ein Fahrzeug, Schiffsseite 60 s, Container bei Bay 10, Reihe 3, Lage 1; Ende der Übergabe von Container k."""
    kranfahrt = runde(max(zeit(10 * 6.5, 4.0, 0.4), zeit(3 * 2.8, 1.0, 0.3)))
    greifen = runde(zeit(13.0, 1.2, 0.5) + 2.0 + zeit(13.0, 0.6, 0.35))
    auftrag = 2 * kranfahrt + 2 * greifen                      # Teil 1 (fahren, greifen, zurück) und Absetzen am Boden
    fahrt = runde(zeit(20 + 60, 4.0, 0.5) * 1.2)               # Block 0 (x 20, y 60) nach Brücke 0 (x 40, y 0)
    absetzen = 20000 if variante == "STRADDLE" else 0         # beim Rahmen bleibt das Fahrzeug in der Spur
    hinten = 20000 + fahrt + absetzen + 30000
    if h:                                                     # der Kran arbeitet lückenlos: Ende von Container k = (k+1)·Auftrag + Rest
        return [(k + 1) * auftrag + hinten for k in range(n)]
    erg, zuteilung = [], 0
    for _ in range(n):
        erg.append(zuteilung + auftrag + hinten)
        # frei wieder: Rahmen am Ende der Übergabe, Straddle am Ende des Absetzens
        zuteilung = erg[-1] if variante == "RAHMEN" else erg[-1] - 30000
    return erg


@pytest.mark.parametrize("variante", VARIANTEN)
@pytest.mark.parametrize("h", [0, 1, 2])
def test_handfall(variante, h):
    n = 5
    a = an.Anlage(n_fahrzeuge=1, variante=variante, betrieb="laden", n_bruecken=1, n_bloecke=1, n_container=n)
    d = an.Daten(block=((0,) * n,), bay=((10,) * n,), reihe=((3,) * n,), lage=((1,) * n,),
                 schiff_ms=((60000,) * n,), stillstand_ms=((0,) * n,))
    erg = ts_vorab.laufe(a, 1, vorab=h, protokoll=True, daten=d)
    assert not erg.verklemmt
    assert [s[1] for s in erg.saetze if s[0] == "ueb_e"] == handfall_erwartet(variante, h, n)
