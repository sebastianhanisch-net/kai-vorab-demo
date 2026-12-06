"""Läufe auswerten: Einzellauf, Kennzahlen, vorgerechnete Werte, Vergleiche und Urteils-Texte.

Alles ohne Streamlit, damit App, Vorrechnen und Tests dieselben Funktionen benutzen.
"""

import json
import math
from dataclasses import dataclass
from pathlib import Path

import tk_anlage as an
import tk_masse as tm
import ts_vorab
import vab_constants as C

PRECOMPUTED = Path(__file__).resolve().parent / "precomputed.json"
FELDER = ("ganz", "lag", "warten", "belegt")


def anlage(bauart: str, fahrzeuge: int, plaetze: int, stillstand: bool, fenster: str = C.FENSTER_STANDARD, n_container: int = C.N_CONTAINER) -> an.Anlage:
    """`fahrzeuge` zählt je Brücke; die Anlage bekommt die Summe über die drei Brücken als gemeinsamen Pool."""
    return an.Anlage(variante=bauart, betrieb=an.LADEN, n_fahrzeuge=C.N_BRUECKEN * fahrzeuge, plaetze_block=plaetze, stillstand=stillstand,
                     fenster=C.FENSTER_WERT[fenster], n_container=n_container)


def vorlauf_zulaessig(bauart: str, vorab: int) -> int:
    """Beim ATT ohne Rahmen gibt es kein Vorab-Auslagern: der Vorlauf ist 0."""
    return 0 if bauart == an.ATT else vorab


# ------------------------------------------------------------------ Kennzahlen eines Laufs

def umschlag_ganz(je_bruecke, n_container: int) -> float:
    """Hauptmaß: Container je Brücke geteilt durch die Stunden, bis die LETZTE Brücke fertig ist."""
    return n_container / (max(z[-1] for z in je_bruecke) / tm.STUNDE_MS)


def block_kennzahlen(saetze, a: an.Anlage) -> dict:
    """Aus dem Protokoll: Anteil der Container, die beim Eintreffen des Fahrzeugs schon am Block lagen, mittlere Wartezeit des Fahrzeugs am Block in
    Sekunden (bis sein Container bereit ist) und die größte gleichzeitige Belegung der Übergabeplätze eines Blocks.
    Rahmen und Straddle: bereit = der Container liegt (Beginn der Aufnahme). ATT ohne Rahmen: nichts liegt vorab da; bereit = der Kran hat den
    Container auf das Fahrzeug gesetzt (kran_e); belegt sind die Plätze mit einem ATT darauf."""
    att = a.block_wie_att
    aktuell, ankunft, liegt, bereit = {}, {}, {}, {}
    belegt, groesste = [0] * a.n_bloecke, 0
    for satz in saetze:
        art, t = satz[0], satz[1]
        if art == "zuteilung":
            aktuell[satz[2]] = (satz[3], satz[4])
        elif art == "ankunft" and satz[3] >= a.n_bruecken and satz[2] in aktuell:
            ankunft.setdefault(aktuell[satz[2]], t)
        elif art == ("block_an" if att else "platz_ein"):
            if not att:
                liegt[(satz[3], satz[4])] = t
            belegt[satz[2]] += 1
            groesste = max(groesste, belegt[satz[2]])
        elif art == ("block_ab" if att else "platz_aus"):
            belegt[satz[2]] -= 1
            if not att:
                bereit[(satz[3], satz[4])] = t - a.fz_aufnehmen_ms
        elif art == "kran_e" and att:
            bereit[(satz[3], satz[4])] = t
    if not ankunft:
        return {"lag": 0.0, "warten": 0.0, "belegt": groesste}
    lag = sum(liegt.get(s, 1 << 60) <= t for s, t in ankunft.items())
    warten = sum(max(0, bereit[s] - t) for s, t in ankunft.items())
    return {"lag": lag / len(ankunft), "warten": warten / len(ankunft) / 1000, "belegt": groesste}


@dataclass
class Einzellauf:
    anlage: object
    seed: int
    vorab: int
    reserve: int
    verklemmt: bool
    werte: dict | None              # FELDER
    fertigzeiten: list              # je Brücke die Fertigzeiten in ms (bei einem verklemmten Lauf nur die bis zum Stand)
    kopf: dict
    saetze: list
    stand_ms: int = 0               # Zeitpunkt des letzten Ereignisses


def einzellauf(a: an.Anlage, seed: int, vorab: int = 0, reserve: int = 0) -> Einzellauf:
    r = ts_vorab.laufe(a, seed, vorab, reserve, protokoll=True)
    je = tm.zeiten_je_bruecke(r.fertig, a.n_bruecken)
    if r.verklemmt:
        return Einzellauf(a, seed, vorab, reserve, True, None, je, r.kopf, r.saetze, r.ende)
    werte = {"ganz": umschlag_ganz(je, a.n_container), **block_kennzahlen(r.saetze, a)}
    return Einzellauf(a, seed, vorab, reserve, False, werte, je, r.kopf, r.saetze, r.ende)


def grenze_ganz(a: an.Anlage, seed: int) -> float:
    """Brückengrenze G im selben Maß: Umschlag, wenn keine Brücke je wartet (folgt allein aus den gezogenen Dauern)."""
    ideal = tm.ideale_zeiten(a, an.zieh_daten(a, seed))
    return umschlag_ganz(ideal, a.n_container)


# ------------------------------------------------------------------ vorgerechnete Werte

def schluessel(bauart: str, fahrzeuge: int, plaetze: int, stillstand: bool, vorab: int = 0, reserve: int = 0, fenster: str = C.FENSTER_STANDARD) -> str:
    return "%s|%d|%d|%d|%s|%d|%d" % (bauart, fahrzeuge, plaetze, int(stillstand), fenster, vorab, reserve)


def lade_precomputed(pfad: Path = PRECOMPUTED) -> dict:
    return json.loads(pfad.read_text(encoding="utf-8"))


def vorhanden(daten: dict, *args, **kw) -> bool:
    return schluessel(*args, **kw) in daten["laeufe"]


def werte(daten: dict, bauart: str, fahrzeuge: int, plaetze: int, stillstand: bool, vorab: int = 0, reserve: int = 0,
          fenster: str = C.FENSTER_STANDARD, feld: str = "ganz") -> list:
    """Werte aller Zufalls-Seeds; verklemmte Läufe stehen als None."""
    return daten["laeufe"][schluessel(bauart, fahrzeuge, plaetze, stillstand, vorab, reserve, fenster)][feld]


def beendet(w: list) -> list:
    return [x for x in w if x is not None]


def verklemmt(w: list) -> int:
    return sum(x is None for x in w)


def grenze(daten: dict, stillstand: bool) -> list:
    return daten["grenze"][str(int(stillstand))]


def mittel(w) -> float:
    return sum(w) / len(w)


def mittel_beendet(w: list) -> float | None:
    """Mittel über die beendeten Läufe; None, wenn kein Lauf beendet ist. Verklemmte Läufe fehlen darin: bei Fällen mit verklemmten Läufen
    ist das Mittel nur das der Läufe, die durchkamen."""
    b = beendet(w)
    return mittel(b) if b else None


@dataclass(frozen=True)
class Vergleich:
    prozent: float          # (Mittel a − Mittel b) in Prozent von b
    se: float               # Standardfehler der gepaarten Differenz in Prozent von b
    klasse: str             # "besser" | "schlechter" | "etwas besser" | "etwas schlechter" | "offen" | "unvollständig"
    verworfen: int = 0      # Zufalls-Seeds, in denen a oder b verklemmt ist und die deshalb nicht mitzählen

    @property
    def deutlich(self) -> bool:
        return self.klasse in ("besser", "schlechter")

    @property
    def vergleichbar(self) -> bool:
        """Falsch, wenn weniger als zwei Zufalls-Seeds übrig bleiben: dann gibt es weder Prozent noch Standardfehler."""
        return not math.isnan(self.prozent)


def vergleich(a: list, b: list) -> Vergleich:
    """a gegen b, gepaart je Zufalls-Seed. Deutlich: mindestens 2 % und mindestens 2 Standardfehler; „offen“: unter 2 Standardfehlern.
    Zufalls-Seeds, in denen a oder b verklemmt ist (None), fallen aus; gibt es solche, ist das Ergebnis nie „deutlich“ (Klasse „unvollständig“),
    denn die verbleibenden Seeds sind die, in denen beide durchkamen."""
    paare = [(x, y) for x, y in zip(a, b, strict=True) if x is not None and y is not None]
    verworfen = len(a) - len(paare)
    if len(paare) < 2:
        return Vergleich(math.nan, math.nan, "unvollständig", verworfen)
    diff = [x - y for x, y in paare]
    n, m, basis = len(diff), mittel(diff), mittel([y for _, y in paare])
    se = math.sqrt(sum((d - m) ** 2 for d in diff) / (n - 1) / n)
    prozent, se_prozent = 100 * m / basis, 100 * se / basis
    if m == 0 or abs(m) < C.DEUTLICH_SE * se:
        klasse = "offen"
    else:
        richtung = "besser" if m > 0 else "schlechter"
        klasse = richtung if abs(prozent) >= C.DEUTLICH_PROZENT else "etwas " + richtung
    if verworfen:
        klasse = "unvollständig"
    return Vergleich(prozent, se_prozent, klasse, verworfen)


def gewinn_text(v: Vergleich, fett: bool = False) -> str:
    """Zelle für Tabellen: Prozent mit Vorzeichen; „–“ ohne Vergleich; „*“, wenn verklemmte Läufe ausgenommen sind."""
    if not v.vergleichbar:
        return "–"
    t = "%s %%" % vorzeichen(v.prozent) + ("*" if v.verworfen else "")
    return "**%s**" % t if fett and v.deutlich else t


def gewinn(daten: dict, bauart: str, fahrzeuge: int, plaetze: int, stillstand: bool, vorab: int, vergleich_vorab: int = 0,
           reserve: int = 0, vergleich_reserve: int = 0) -> Vergleich:
    return vergleich(werte(daten, bauart, fahrzeuge, plaetze, stillstand, vorab, reserve),
                     werte(daten, bauart, fahrzeuge, plaetze, stillstand, vergleich_vorab, vergleich_reserve))


# ------------------------------------------------------------------ Darstellung von Zahlen

def komma(x: float, stellen: int = 1) -> str:
    return ("%.*f" % (stellen, x)).replace(".", ",")


def vorzeichen(x: float, stellen: int = 1) -> str:
    """Mit Vorzeichen und echtem Minus; was gerundet null ist, als ±0."""
    text = komma(abs(x), stellen)
    if float(text.replace(",", ".")) == 0:
        return "±" + text
    return ("+" if x > 0 else "−") + text


def aufzaehlung(teile: list) -> str:
    return teile[0] if len(teile) == 1 else ", ".join(teile[:-1]) + " und " + teile[-1]


def kombinationen(n: int) -> str:
    return "1 Kombination" if n == 1 else "%d Kombinationen" % n


def plaetze_text(n: int, dativ: bool = False) -> str:
    """„1 Übergabeplatz“, „2 Übergabeplätze“; im Dativ „2 Übergabeplätzen“."""
    return "1 Übergabeplatz" if n == 1 else "%d Übergabeplätze%s" % (n, "n" if dativ else "")


def vorlauf_text(vorab: int) -> str:
    return "ohne Vorab" if vorab == 0 else "Vorlauf %d" % vorab


# ------------------------------------------------------------------ Urteile (reine Funktionen: (Art, Text))

def verdict_einzel(name_a: str, a: Einzellauf, name_b: str | None, b: Einzellauf | None):
    """Satz zu dem einen Lauf der Seite."""
    for lauf, name in ((a, name_a), (b, name_b)):
        if lauf is not None and lauf.verklemmt:
            return "error", ("„%s“ ist in diesem Lauf verklemmt: Nach %s h geschieht nichts mehr, obwohl noch Container offen sind."
                             % (name, komma(lauf.stand_ms / tm.STUNDE_MS)))
    if b is None:
        return "info", "In diesem einen Lauf schafft „%s“ %s Container je Brückenstunde. Ein Lauf ist kein Mittel." % (name_a, komma(a.werte["ganz"]))
    diff = a.werte["ganz"] - b.werte["ganz"]
    if abs(diff) < 0.05:
        kern = "liegen „%s“ und „%s“ gleichauf" % (name_a, name_b)
    else:
        vorn, hinten = (name_a, name_b) if diff > 0 else (name_b, name_a)
        kern = "schafft „%s“ %s Container je Brückenstunde mehr als „%s“" % (vorn, komma(abs(diff)), hinten)
    return "info", "In diesem einen Lauf %s (dieselben Container, dieselben Dauern der Brücke). Ein Lauf ist kein Mittel." % kern


def verdict_paar(name_a: str, name_b: str, wa: list, wb: list):
    """Mittel über die vorgerechneten Läufe; verklemmte Läufe (None) werden genannt, nicht mitgemittelt."""
    n = len(wa)
    steckt = verklemmt(wa), verklemmt(wb)
    if any(steckt):
        teile = ["„%s“ in %d von %d" % (name, z, n) for name, z in ((name_a, steckt[0]), (name_b, steckt[1])) if z]
        return "warning", "Im Mittel über %d Läufe: verklemmt sind %s Läufen; ein Vergleich der Mittel ist dort nicht möglich." % (n, aufzaehlung(teile))
    v = vergleich(wa, wb)
    fehler = " (Standardfehler %s Prozentpunkte)" % komma(v.se)
    zahl = "%s %%" % vorzeichen(v.prozent) + fehler
    kopf = "Im Mittel über %d Läufe: " % n
    if v.prozent == 0 and v.se == 0:
        return "info", "In allen %d Läufen ergeben „%s“ und „%s“ denselben Umschlag." % (n, name_a, name_b)
    if v.klasse == "offen":
        return "info", kopf + ("zwischen „%s“ und „%s“ ist kein Unterschied zu erkennen: %s, also weniger als zwei Standardfehler."
                               % (name_a, name_b, zahl))
    vorn, hinten = (name_a, name_b) if v.prozent > 0 else (name_b, name_a)
    wert = zahl if v.prozent > 0 else "„%s“ kommt auf %s" % (name_a, zahl)
    if v.deutlich:
        art = "success" if v.prozent > 0 else "warning"
        return art, kopf + "„%s“ liegt deutlich vor „%s“: %s." % (vorn, hinten, wert)
    return "info", kopf + "„%s“ liegt knapp vor „%s“, um weniger als %d %%: %s." % (vorn, hinten, C.DEUTLICH_PROZENT, wert)


def verdict_vorab(je: dict, h: int):
    """Experiment 1. `je`: (Bauart, Fahrzeuge) → Vergleich von Vorlauf h gegen ohne Vorab."""
    vorn = [k for k, v in je.items() if v.klasse == "besser"]
    unvollstaendig = [k for k, v in je.items() if v.verworfen]
    prozente = [v.prozent for v in je.values() if v.vergleichbar]
    zusatz = (" Mindestens ein Lauf ist verklemmt in %s; das zählt nicht als deutlich, die Prozente (mit * markiert) gelten nur für die Zufalls-Seeds, "
              "in denen beide Läufe durchkamen." % kombinationen(len(unvollstaendig))) if unvollstaendig else ""
    if not prozente:
        return "warning", "Mit Vorlauf %d ist in keiner Kombination ein Vergleich möglich, weil zu viele Läufe verklemmt sind.%s" % (h, zusatz)
    kleinste, groesste = min(prozente), max(prozente)
    if len(vorn) == len(je):
        return "success", ("Mit Vorlauf %d liegt der Umschlag in allen %d Kombinationen aus Bauart und Fahrzeugzahl deutlich über dem ohne Vorab: "
                           "zwischen %s und %s %%." % (h, len(je), vorzeichen(kleinste), vorzeichen(groesste)))
    return "info", ("Mit Vorlauf %d liegt der Umschlag in %d von %d Kombinationen aus Bauart und Fahrzeugzahl deutlich über dem ohne Vorab "
                    "(Unterschiede zwischen %s und %s %%).%s" % (h, len(vorn), len(je), vorzeichen(kleinste), vorzeichen(groesste), zusatz))


def verdict_fahrzeuge(je: dict):
    """Experiment 2. `je`: Bauart → (Vergleichswert h = 0 mit der größten Flotte, {(Fahrzeuge, h): Mittel})."""
    teile = []
    for bauart, (ziel, tab) in je.items():
        if ziel is None:
            teile.append("%s: kein Vergleichswert, weil ohne Vorab mit %d Fahrzeugen kein Lauf durchkommt" % (C.BAUART_KURZ[bauart], max(C.FLOTTEN)))
            continue
        ohne = min((f0 for (f0, h0), m in tab.items() if m is not None and h0 == 0 and m >= C.FAHRZEUGE_GLEICH * ziel), default=max(C.FLOTTEN))
        treffer = [(f, h) for (f, h), m in tab.items() if m is not None and f < ohne and h > 0 and m >= C.FAHRZEUGE_GLEICH * ziel]
        if treffer:
            f, h = min(treffer)
            teile.append("%s: schon %d Fahrzeuge je Brücke mit Vorlauf %d erreichen (%s), was ohne Vorab erst %d schaffen (Vergleich mit %d Fahrzeugen)"
                         % (C.BAUART_KURZ[bauart], f, h, komma(tab[(f, h)]), ohne, max(C.FLOTTEN)))
        else:
            teile.append("%s: keine kleinere Flotte erreicht mit Vorab, was %d Fahrzeuge je Brücke ohne Vorab schaffen" % (C.BAUART_KURZ[bauart], ohne))
    gefunden = any("schon" in t for t in teile)
    return ("success" if gefunden else "info"), "; ".join(teile) + " (Mittel über %d Läufe, mindestens %d %% des Vergleichswerts)." % (
        len(C.MESS_SEEDS), round(100 * C.FAHRZEUGE_GLEICH))


def verdict_grenze(je: dict):
    """Experiment 3. `je`: Bauart → {Vorlauf: Mittel über die Fahrzeugzahlen} und G (Mittel)."""
    teile = []
    for bauart, (reihe, g) in je.items():
        reihe = {h: m for h, m in reihe.items() if m is not None}
        hs = sorted(reihe)
        if len(hs) < 2:
            teile.append("%s: zu wenige Vorlaufwerte mit durchgekommenen Läufen" % C.BAUART_KURZ[bauart])
            continue
        letzter, davor = hs[-1], hs[-2]
        teile.append("%s: Vorlauf %d erreicht im Mittel über die Fahrzeugzahlen %s Container je Brückenstunde, %s %% der Brückengrenze %s; gegen Vorlauf %d sind das %s %%"
                     % (C.BAUART_KURZ[bauart], letzter, komma(reihe[letzter]), komma(100 * reihe[letzter] / g, 0), komma(g), davor,
                        vorzeichen(100 * (reihe[letzter] / reihe[davor] - 1))))
    return "info", "; ".join(teile) + "."


def verdict_fenster(zeilen: dict, n: int):
    """Experiment 4. `zeilen`: Beschriftung → (Mittel der beendeten Läufe oder None, Zahl verklemmter Läufe)."""
    steckt = {name: z for name, (_, z) in zeilen.items() if z}
    if not steckt:
        return "info", "In keiner Zeile ist ein Lauf verklemmt."
    teile = ["„%s“ in %d von %d" % (name, z, n) for name, z in steckt.items()]
    return "warning", "Verklemmt sind Läufe bei %s." % aufzaehlung(teile)


def verdict_reserve(je: dict, n: int):
    """Experiment 5. `je`: (Vorlauf, Reserve) → (Mittel, Zahl verklemmter Läufe) über alle gezeigten Fälle."""
    steckt = sum(z for _, z in je.values())
    frei = {k: m for k, (m, _) in je.items() if m is not None}
    text = "Ohne Reserve sind in keinem der %d Läufe je Fall Läufe verklemmt." % n if not steckt else "Verklemmt sind %d Läufe." % steckt
    for h in sorted({h for h, _ in frei}):
        if (h, 0) in frei and (h, 1) in frei:
            text += " Bei Vorlauf %d liegt Reserve 1 im Mittel %s %% gegenüber Reserve 0." % (h, vorzeichen(100 * (frei[(h, 1)] / frei[(h, 0)] - 1)))
    return ("info" if not steckt else "warning"), text


def verdict_alle(je: dict, h: int):
    """Experiment 6. `je`: (Bauart, Fahrzeuge) → Vergleich von Vorlauf h gegen ohne Vorab."""
    deutlich = sum(v.klasse == "besser" for v in je.values())
    offen = sum(v.klasse == "unvollständig" for v in je.values())
    zusatz = " Mindestens ein Lauf ist verklemmt in %s; das zählt nicht mit." % kombinationen(offen) if offen else ""
    return ("success" if deutlich == len(je) else "info"), "Vorlauf %d ist in %d von %d Kombinationen deutlich besser als ohne Vorab.%s" % (h, deutlich, len(je), zusatz)
