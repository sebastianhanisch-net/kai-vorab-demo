"""Jede Bauart und jeder Vorlauf: Der unabhängige Protokollprüfer findet nichts, und die Draufsicht baut aus dem Protokoll eine Seite,
die ihr Skript abspielen kann."""

import shutil
import subprocess
from pathlib import Path

import pytest

import tk_anlage as an
import tk_pruefer
import tk_szene
import vab_constants as C
import vab_evaluation as ev

NODE = shutil.which("node")


@pytest.mark.parametrize("h,r", [(0, 0), (1, 0), (2, 0), (4, 1), (8, 0), (16, 2)])
@pytest.mark.parametrize("bauart", C.VORAB_BAUARTEN)
def test_protokoll_ohne_befund(bauart, h, r):
    a = ev.anlage(bauart, 3, 4, True, n_container=220)
    lauf = ev.einzellauf(a, 31, h, r)
    assert not lauf.verklemmt
    assert tk_pruefer.pruefe(lauf.kopf, lauf.saetze) == []


def test_att_ohne_rahmen_hat_kein_vorab():
    a = ev.anlage(an.ATT, 3, 4, False, n_container=100)
    assert tk_pruefer.pruefe(*(lambda r: (r.kopf, r.saetze))(ev.einzellauf(a, 31, 0))) == []
    with pytest.raises(ValueError):
        ev.einzellauf(a, 31, 2)


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
@pytest.mark.parametrize("bauart,h", [(an.RAHMEN, 4), (an.STRADDLE, 0)])
def test_skript_der_draufsicht(tmp_path, bauart, h):
    a = an.Anlage(variante=bauart, betrieb="laden", n_fahrzeuge=6, n_container=220, stillstand=True)
    lauf = ev.einzellauf(a, 23, h)
    szene = tk_szene.szene(lauf.kopf, lauf.saetze, von=3_600_000, dauer_s=600)
    seite = tmp_path / "seite.html"
    seite.write_text(tk_szene.seite([(ev.vorlauf_text(h), szene)]), encoding="utf-8")
    lauf = subprocess.run([NODE, str(Path(__file__).with_name("draufsicht_pruefen.js")), str(seite)], capture_output=True, text=True,
                          encoding="utf-8", timeout=120)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
