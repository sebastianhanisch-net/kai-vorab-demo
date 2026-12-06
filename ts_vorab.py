"""Vorab-Auslagern beim Laden (VORAB.md): der Stapelkran arbeitet für die nächsten Container einer Brücke, bevor ihnen ein Fahrzeug zugeteilt ist.

Eine Unterklasse des Terminals aus ``ts_sim``; der Ablauf des Kerns bleibt unverändert. Mit ``vorab`` = 0 ist der Lauf bitgleich dem Lauf von
``ts_sim.laufe``. Gilt nur beim Laden mit ``RAHMEN`` oder ``STRADDLE``: Beim ATT gibt es ohne Fahrzeug nichts, worauf der Kran absetzen könnte.
"""

import ts_sim  # zuerst: setzt in der Quelle den Suchpfad auf die tk_-Module
from ts_sim import Kranauftrag, UnzulaessigeEntscheidung

import tk_anlage as an  # noqa: E402
import tk_protokoll as tp  # noqa: E402
import tk_regeln as rg  # noqa: E402


class VorabTerminal(ts_sim.Terminal):
    """``vorab`` (h): für die nächsten h noch nicht zugeteilten Container jeder Brücke gibt es schon Kranaufträge.
    ``reserve`` (r): ein Auftrag ohne Fahrzeug beginnt nur, wenn mehr als r Übergabeplätze des Blocks frei sind."""

    def __init__(self, anlage, daten, verfahren, protokoll, vorab=0, reserve=0):
        if vorab < 0 or reserve < 0:
            raise ValueError("vorab und reserve müssen mindestens 0 sein")
        if vorab and (not anlage.laden or anlage.block_wie_att):
            raise ValueError("Vorab-Auslagern gibt es nur beim Laden mit RAHMEN oder STRADDLE")
        self.vorab, self.reserve = vorab, reserve
        self.vorab_auftrag = {}                  # (Brücke, Container) → Kranauftrag ohne Fahrzeug
        super().__init__(anlage, daten, verfahren, protokoll)
        self.stufen = self.stufen + (self.stufe_vorab,)

    def stufe_vorab(self):
        """Aufträge ohne Fahrzeug für die nächsten h noch nicht zugeteilten Container jeder Brücke (ein Durchgang, nach den anderen Stufen)."""
        if not self.vorab:
            return False
        geaendert = False
        for b in range(self.nb):
            z = self.zugeteilt[b]
            for k in range(z, min(self.nc, z + self.vorab)):
                if (b, k) not in self.vorab_auftrag:
                    j = self.d.block[b][k]
                    self.vorab_auftrag[(b, k)] = self.neuer_auftrag(
                        Kranauftrag(self.takt, j, b, k, self.kran_auslagern, self.darf_vorab))
                    geaendert = True
        return geaendert

    def darf_vorab(self, j, auftrag):
        if auftrag.fahrzeug is not None:
            return self.darf_auslagern(j, auftrag)
        return self.uebergabeplaetze[j].frei - self.reserve > 0

    def waehlbar(self, j):
        """Vorrang: Gibt es beginnbare Aufträge mit Fahrzeug, sind nur diese wählbar."""
        beginnbar = {s: a for s, a in self.auftraege[j].items() if a.darf_beginnen(j, a)}
        mit_fahrzeug = [s for s, a in beginnbar.items() if a.fahrzeug is not None]
        return tuple(sorted(mit_fahrzeug if mit_fahrzeug else beginnbar))

    def zuteilung(self):
        """Wie im Kern; hat der Container schon einen Auftrag, übernimmt das Fahrzeug ihn. Ohne Vorlauf ist es der Kern selbst."""
        if not self.vorab:
            return super().zuteilung()
        if not self.entscheidung_moeglich():
            return False
        wahl = self.verfahren.fahrzeug(self.lage())
        if wahl is None:
            return False
        v, b = wahl
        if v not in self.freie or not 0 <= b < self.nb or not self.zulaessig(b):
            raise UnzulaessigeEntscheidung("Zuteilung Fahrzeug %r an Brücke %r bei t=%d" % (v, b, self.takt.jetzt))
        ereignis = self.freie.pop(v)[1]
        self.zuteilungen.append((self.takt.jetzt, v, b))
        k, j = self.zugeteilt[b], self.naechster_block(b)
        self.satz("zuteilung", v, b, k)
        auftrag = self.vorab_auftrag.pop((b, k), None)
        if auftrag is None:
            auftrag = self.neuer_auftrag(Kranauftrag(self.takt, j, b, k, self.kran_auslagern, self.darf_vorab, fahrzeug=v))
        else:
            auftrag.fahrzeug = v
        ereignis.succeed(auftrag)
        self.zugeteilt[b] += 1
        return True


def laufe(anlage, seed, vorab=0, reserve=0, protokoll=False, daten=None):
    """Ein Lauf mit F1 und K1; Schnittstelle und Ergebnisfelder wie ``ts_sim.laufe``."""
    if daten is None:
        daten = an.zieh_daten(anlage, seed)
    verfahren = rg.Einfach()
    verfahren.start(anlage)
    t = VorabTerminal(anlage, daten, verfahren, protokoll, vorab, reserve)
    verklemmt, grund = t.laufe()
    return ts_sim.Ergebnis(anlage, seed, t.fertig, t.zuteilungen, t.kranstarts, t.eingelagert, t.takt.jetzt, verklemmt, grund,
                           tp.kopf(anlage, daten) if protokoll else None, t.saetze)
