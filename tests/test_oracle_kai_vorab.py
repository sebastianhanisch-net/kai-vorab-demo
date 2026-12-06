"""Orakel: Handfall, Vorab-Regeln am Protokoll und die Kennzahlen auf einem zweiten Rechenweg.

Alles hier ist aus der Beschreibung neu hingeschrieben (eigene Fahr- und Kranformeln, eigene Zähler allein aus dem Ablaufprotokoll,
Kennzahlen aus den Sätzen des Fahrzeugs statt aus denen des Übergabeplatzes); aus der Demo wird nur gelesen, was geprüft werden soll.
Dazu kommt außerhalb dieses Ordners ein Lauf-für-Lauf-Vergleich mit einer blind gebauten zweiten Umsetzung (README, „Wie geprüft“).
"""

import math
from math import floor, sqrt

import pytest

import tk_anlage as an
import vab_constants as C
import vab_evaluation as ev

NB, NY = 3, 6


# ------------------------------------------------------------------ Orakel: Fahrzeiten

def _ort(i):
    """Orte 0–2: Brücken (x = 40, 120, 200 m; y = 0). Orte 3–8: Blöcke (x = 20, 60, … 220 m; y = 60 m)."""
    return (40 + 80 * i, 0) if i < NB else (20 + 40 * (i - NB), 60)


def _fahrzeit(a, b) -> int:
    """Millisekunden: Manhattan-Weg, 4 m/s, 0,5 m/s², mal 1,2."""
    d = abs(_ort(a)[0] - _ort(b)[0]) + abs(_ort(a)[1] - _ort(b)[1])
    if d == 0:
        return 0
    s = d / 4.0 + 4.0 / 0.5 if d >= 4.0 * 4.0 / 0.5 else 2.0 * math.sqrt(d / 0.5)
    return math.floor(s * 1.2 * 1000.0 + 0.5)


def test_fahrzeiten():
    kern = an.fahrzeiten(NB, NY, 1.2, False)
    assert [list(z) for z in kern] == [[_fahrzeit(a, b) for b in range(NB + NY)] for a in range(NB + NY)]
    assert _fahrzeit(0, 3) == 33_600 and _fahrzeit(3, 4) == 21_600          # von Hand: 80 m und 40 m


# ------------------------------------------------------------------ Orakel: Handfall

def _runde(s):
    return int(floor(s * 1000.0 + 0.5))


def _zeit(d, v, a):
    if d <= 0:
        return 0.0
    return d / v + v / a if d >= v * v / a else 2.0 * sqrt(d / a)


def _erwartet(h, n):
    """Eine Brücke, ein Block, ein Fahrzeug, alle Container bei Bay 10, Reihe 3, Lage 1, Rahmen. Ende der Übergabe je Container.

    Auftrag = 2 Kranfahrten + 2 Greifen; Fahrzeug: Fahrt 33,6 s, Aufnehmen 20 s, Übergabe 30 s (beim Rahmen setzt das Fahrzeug nicht selbst ab).
    Ohne Vorab beginnt der Auftrag mit der Zuteilung; mit Vorab folgen die Aufträge lückenlos aufeinander."""
    kranfahrt = _runde(max(_zeit(10 * 6.5, 4.0, 0.4), _zeit(3 * 2.8, 1.0, 0.3)))
    greifen = _runde(_zeit(13.0, 1.2, 0.5) + 2.0 + _zeit(13.0, 0.6, 0.35))
    auftrag = 2 * kranfahrt + 2 * greifen
    fahrt = _runde(_zeit(20 + 60, 4.0, 0.5) * 1.2)
    hinten = 20_000 + fahrt + 30_000
    if h:
        return [(k + 1) * auftrag + hinten for k in range(n)]
    ergebnis, zuteilung = [], 0
    for _ in range(n):
        ergebnis.append(zuteilung + auftrag + hinten)
        zuteilung = ergebnis[-1]
    return ergebnis


@pytest.mark.parametrize("h", [0, 1, 2])
def test_handfall_eine_bruecke_ein_fahrzeug(h):
    a = an.Anlage(n_fahrzeuge=1, variante=an.RAHMEN, betrieb=an.LADEN, n_bruecken=1, n_bloecke=1, n_container=5)
    d = an.Daten(block=((0,) * 5,), bay=((10,) * 5,), reihe=((3,) * 5,), lage=((1,) * 5,), schiff_ms=((60_000,) * 5,), stillstand_ms=((0,) * 5,))
    import ts_vorab
    erg = ts_vorab.laufe(a, 1, h, 0, protokoll=True, daten=d)
    assert not erg.verklemmt
    assert [s[1] for s in erg.saetze if s[0] == "ueb_e"] == _erwartet(h, 5)


# ------------------------------------------------------------------ Orakel: Vorab-Regeln am Protokoll

def _regeln_am_protokoll(lauf, vorab, reserve):
    """Geht das Protokoll durch und führt die Zähler selbst. Gibt die Funde als Liste zurück (leer = in Ordnung)."""
    a, funde = lauf.anlage, []
    zugeteilt = [0] * a.n_bruecken
    zuteil_satz, belegt = {}, [0] * a.n_bloecke
    lag, aufgenommen, kran_beginn, block_von = {}, {}, {}, {}
    for i, s in enumerate(lauf.saetze):
        art, t = s[0], s[1]
        if art == "zuteilung":
            zuteil_satz[(s[3], s[4])] = i
            zugeteilt[s[3]] += 1
        elif art == "kran_a":
            j, b, k = s[2], s[3], s[4]
            kran_beginn[(b, k)], block_von[(b, k)] = i, j
            if k >= zugeteilt[b] + vorab:                               # nur die nächsten h noch nicht zugeteilten Container
                funde.append(("außerhalb des Vorlaufs", b, k, t))
            mit_fahrzeug = (b, k) in zuteil_satz
            frei = a.plaetze_block - belegt[j]
            if frei - (0 if mit_fahrzeug else reserve) <= 0:
                funde.append(("kein freier Platz", j, b, k, t, mit_fahrzeug))
        elif art == "platz_ein":
            j, b, k = s[2], s[3], s[4]
            belegt[j] += 1
            if belegt[j] > a.plaetze_block:
                funde.append(("Platz überbelegt", j, t))
            if (b, k) in lag:
                funde.append(("doppelt ausgelagert", b, k))
            lag[(b, k)] = t
            if vorab == 0 and (b, k) not in zuteil_satz:
                funde.append(("ohne Vorab vor der Zuteilung ausgelagert", b, k))
        elif art == "platz_aus":
            j, b, k = s[2], s[3], s[4]
            belegt[j] -= 1
            if (b, k) not in lag:
                funde.append(("aufgenommen vor dem Auslagern", b, k))
            if (b, k) in aufgenommen:
                funde.append(("doppelt aufgenommen", b, k))
            aufgenommen[(b, k)] = t
    if len(lag) != a.n_bruecken * a.n_container or len(aufgenommen) != len(lag):
        funde.append(("nicht jeder Container einmal aus- und aufgenommen", len(lag), len(aufgenommen)))
    # Vorrang: Beginnt ein Auftrag ohne Fahrzeug, darf auf demselben Block kein Auftrag mit Fahrzeug warten, der noch nicht begonnen hat
    for (b, k), i in kran_beginn.items():
        if (b, k) in zuteil_satz and zuteil_satz[(b, k)] < i:
            continue
        for (b2, k2), i2 in kran_beginn.items():
            if block_von[(b2, k2)] == block_von[(b, k)] and (b2, k2) in zuteil_satz and zuteil_satz[(b2, k2)] < i < i2:
                funde.append(("Vorrang verletzt", block_von[(b, k)], (b, k), (b2, k2)))
    return funde


@pytest.mark.parametrize("bauart", C.VORAB_BAUARTEN)
@pytest.mark.parametrize("plaetze,h,r", [(4, 0, 0), (4, 1, 0), (4, 2, 1), (4, 4, 1), (4, 8, 2), (8, 4, 0), (8, 16, 0), (4, 16, 1)])
def test_vorab_regeln(bauart, plaetze, h, r):
    a = ev.anlage(bauart, 3, plaetze, True, n_container=150)
    for seed in (5000, 5001):
        lauf = ev.einzellauf(a, seed, h, r)
        assert not lauf.verklemmt
        assert _regeln_am_protokoll(lauf, h, r) == [], (seed,)


def test_vorab_lagert_vor_der_zuteilung_aus():
    """Ohne diese Eigenschaft wäre ein Vorlauf von 4 nur ein Name: Mit Vorab liegen Container schon am Block, bevor ihnen ein Fahrzeug gehört."""
    a = ev.anlage(an.RAHMEN, 4, 4, False, n_container=150)
    lauf = ev.einzellauf(a, 5000, 4, 0)
    zuteil = {(s[3], s[4]): s[1] for s in lauf.saetze if s[0] == "zuteilung"}
    vorher = sum(1 for s in lauf.saetze if s[0] == "platz_ein" and s[1] < zuteil[(s[3], s[4])])
    assert vorher > 20


# ------------------------------------------------------------------ Orakel: Kennzahlen aus den Sätzen des Fahrzeugs

def _kennzahlen_aus_fahrzeugsaetzen(lauf):
    """Anteil der Container, die beim Eintreffen des Fahrzeugs schon lagen, und mittlere Wartezeit, aus ankunft, fz_a und platz_ein."""
    a = lauf.anlage
    ankunft, beginn, lag = {}, {}, {}
    letzte = {}                                                          # Fahrzeug → (Ort, Zeit) seiner letzten Ankunft
    for s in lauf.saetze:
        if s[0] == "ankunft":
            letzte[s[2]] = (s[3], s[1])
        elif s[0] == "fz_a" and s[6] == "aufnehmen":
            ort, t_an = letzte[s[2]]
            assert ort == s[3] and ort >= a.n_bruecken                   # aufgenommen wird am Block, an dem das Fahrzeug eben angekommen ist
            ankunft[(s[4], s[5])], beginn[(s[4], s[5])] = t_an, s[1]
        elif s[0] == "platz_ein":
            lag[(s[3], s[4])] = s[1]
    n = len(ankunft)
    return sum(lag[c] <= t for c, t in ankunft.items()) / n, sum(beginn[c] - t for c, t in ankunft.items()) / n / 1000, n


@pytest.mark.parametrize("bauart,h,still", [(an.RAHMEN, 0, False), (an.RAHMEN, 4, True), (an.STRADDLE, 2, False), (an.STRADDLE, 16, True)])
def test_kennzahlen_zweiter_weg(bauart, h, still):
    a = ev.anlage(bauart, 3, 4, still, n_container=200)
    lauf = ev.einzellauf(a, 5002, h)
    lag, warten, n = _kennzahlen_aus_fahrzeugsaetzen(lauf)
    assert n == a.n_bruecken * a.n_container
    assert lauf.werte["lag"] == pytest.approx(lag) and lauf.werte["warten"] == pytest.approx(warten)
    letzte = max(s[1] for s in lauf.saetze if s[0] == "fertig")
    assert lauf.werte["ganz"] == pytest.approx(a.n_container / (letzte / 3_600_000))


def test_mit_vorab_liegt_viel_mehr_vor_dem_fahrzeug():
    """Ohne Vorab entsteht der Kranauftrag erst mit der Zuteilung; ein Container liegt also nur dann schon da, wenn das Fahrzeug langsamer
    war als der Kran (ein kleiner Anteil). Mit Vorab (h = 8) liegt ein sehr viel größerer Teil schon da."""
    a = ev.anlage(an.RAHMEN, 6, 4, False, n_container=200)
    ohne = ev.einzellauf(a, 5000, 0).werte["lag"]
    mit = ev.einzellauf(a, 5000, 8).werte["lag"]
    assert mit > ohne + 0.3
