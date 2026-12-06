"""Rechnet die Werte der Experimente vor und schreibt precomputed.json.

    python generate_precomputed.py [Prozesse]

Rahmen und Straddle: 4 Fahrzeugzahlen × 4 Platzzahlen (1, 2, 4, 8) × ohne/mit Stillstände × (6 Vorlaufwerte mit Reserve 0 und 2 Reserven bei Vorlauf 4 und 8)
= 640 Einstellungen; ATT ohne Rahmen: 32 Einstellungen ohne Vorab; größeres Auftragsfenster ohne Vorab: 48 Einstellungen (nur 4 Plätze);
je Einstellung 50 Zufalls-Seeds.
"""

import itertools
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import tk_anlage as an
import vab_constants as C
import vab_evaluation as ev


def auftraege() -> list:
    """(Bauart, Fahrzeuge, Plätze, Stillstand, Vorlauf, Reserve, Fenster)."""
    aus = []
    for bauart, fz, pl, still in itertools.product(C.VORAB_BAUARTEN, C.FLOTTEN, C.PLAETZE, (False, True)):
        aus += [(bauart, fz, pl, still, h, 0, C.FENSTER_STANDARD) for h in C.VORLAEUFE]
        aus += [(bauart, fz, pl, still, h, r, C.FENSTER_STANDARD) for h in C.RESERVE_MIT_H for r in C.RESERVEN if r]
    for fz, pl, still in itertools.product(C.FLOTTEN, C.PLAETZE, (False, True)):
        aus.append((an.ATT, fz, pl, still, 0, 0, C.FENSTER_STANDARD))
    for bauart, fz, still, fenster in itertools.product(C.VORAB_BAUARTEN, C.FLOTTEN, (False, True), C.FENSTER_GROESSER):
        aus.append((bauart, fz, C.PLAETZE_FENSTER, still, 0, 0, fenster))
    return aus


def rechne(auftrag, seeds=C.MESS_SEEDS) -> dict:
    bauart, fz, pl, still, h, r, fenster = auftrag
    a = ev.anlage(bauart, fz, pl, still, fenster)
    aus = {f: [] for f in ev.FELDER}
    for seed in seeds:
        lauf = ev.einzellauf(a, seed, h, r)
        for f in ev.FELDER:
            aus[f].append(None if lauf.verklemmt else lauf.werte[f])
    return {"ganz": aus["ganz"], "lag": [None if x is None else round(x, 4) for x in aus["lag"]],
            "warten": [None if x is None else round(x, 3) for x in aus["warten"]], "belegt": aus["belegt"]}


def main(prozesse: int):
    """Rechnet nur, was in `precomputed.json` noch fehlt; ohne die Datei alles."""
    daten = {"seeds": list(C.MESS_SEEDS), "laeufe": {}, "grenze": {}}
    if ev.PRECOMPUTED.exists():
        daten = ev.lade_precomputed()
    alle = [a for a in auftraege() if ev.schluessel(*a) not in daten["laeufe"]]
    print("%d Aufträge zu rechnen" % len(alle), flush=True)
    t0 = time.perf_counter()
    for still in (False, True):
        a = ev.anlage(an.RAHMEN, 2, 4, still)
        daten["grenze"][str(int(still))] = [ev.grenze_ganz(a, s) for s in C.MESS_SEEDS]
    with ProcessPoolExecutor(max_workers=prozesse) as pool:
        for i, (auftrag, ergebnis) in enumerate(zip(alle, pool.map(rechne, alle)), 1):
            daten["laeufe"][ev.schluessel(*auftrag)] = ergebnis
            if i % 20 == 0:
                print("%d von %d Aufträgen, %.0f s" % (i, len(alle), time.perf_counter() - t0), flush=True)
    daten["laeufe"] = {k: daten["laeufe"][k] for k in sorted(daten["laeufe"])}
    ev.PRECOMPUTED.write_bytes((json.dumps(daten, separators=(",", ":")) + "\n").encode("utf-8"))
    print("fertig: %d Läufe, %.0f s" % (len(alle) * len(C.MESS_SEEDS), time.perf_counter() - t0), flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
