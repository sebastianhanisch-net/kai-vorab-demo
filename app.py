"""Vorab auslagern: Der Stapelkran arbeitet voraus - Vorab-Auslagern am Kai, interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ereignisdiskretes Modell der Seeseite eines Containerterminals (Brücken, Fahrzeuge, Stapelkräne), hier nur beim Laden. Alle Anlagenwerte sind Annahmen;
das Modell ist nicht validiert. Kern: tk_*.py und ts_*.py (Kopie aus der gemeinsamen Quelle der Reihe), Seite und Auswertung: vab_*.py.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden

import tk_szene
import vab_constants as C
import vab_evaluation as ev
import vab_visualization as vis
from vab_layout import dunkles_design, kopf_css
from vab_pdf_export import bericht
from vab_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

komma = ev.komma
STUECK_1 = "https://sebastianhanisch-kai-entkopplung-demo.streamlit.app"
STUECK_2 = "https://sebastianhanisch-kai-zuteilung-demo.streamlit.app"

st.set_page_config(page_title="Vorab-Auslagern am Kai – Sebastian Hanisch", layout="wide")


@st.cache_resource(show_spinner=False)
def _vorgerechnet():
    return ev.lade_precomputed()


@st.cache_data(show_spinner=False, max_entries=32)
def _lauf(bauart, fahrzeuge, plaetze, stillstand, fenster, vorab, reserve, seed):
    """Ein Lauf, auf das eingedampft, was die Seite braucht (das Protokoll selbst wäre zu groß für den Zwischenspeicher)."""
    r = ev.einzellauf(ev.anlage(bauart, fahrzeuge, plaetze, stillstand, fenster), seed, vorab, reserve)
    von = max(0, r.stand_ms - C.SZENE_VERKLEMMT_S * 1000) if r.verklemmt else C.SZENE_AB_H * 3_600_000
    try:
        r.szene = tk_szene.szene(r.kopf, r.saetze, von=von)
    except Exception:                                   # eine Draufsicht für einen Lauf, der früh stehen bleibt, ist nur ein Zusatz
        r.szene = None
    r.kopf, r.saetze = None, None
    return r


def lauf_text(vorab):
    return "Ohne Vorab" if vorab == 0 else ev.vorlauf_text(vorab)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in vab_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("📦 Vorab auslagern: Der Stapelkran arbeitet voraus")
st.markdown(
    """
Beim Laden holt der Stapelkran einen Container aus dem Stapel und stellt ihn auf einen Übergabeplatz, von dem ein Fahrzeug ihn zur Containerbrücke bringt.
Im Modell ohne Vorab beginnt der Kran erst, wenn dem Container ein Fahrzeug zugeteilt wird. Das Fahrzeug steht dann oft am Block und **wartet auf den Kran**.
Diese Demo prüft, ob es hilft, den Container **vorab** auszulagern, also schon auf den Platz zu stellen, bevor ein Fahrzeug da ist, und wie weit im
Voraus. Alle Anlagenwerte sind **angenommen**; das Modell ist **nicht validiert**. Drittes Stück der Reihe zum Containerterminal, nach
[Wie viele Fahrzeuge braucht eine Brücke?](%s) und [Zählen oder rechnen](%s)
""" % (STUECK_1, STUECK_2)
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/vorab-auslagern-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Beim Laden eines Schiffs holt ein Stapelkran jeden Container aus dem Lager und stellt ihn für ein Fahrzeug bereit. Fängt er damit erst an, wenn ein Fahrzeug bestellt ist, steht das Fahrzeug oft herum und wartet. Beim **Vorab-Auslagern** holt der Kran die nächsten Container schon früher und stellt sie auf die Übergabeplätze. Wie weit er im Voraus arbeitet, heißt **Vorlauf**. Jeder früh geholte Container belegt aber einen Platz, bis sein Fahrzeug da ist. Und ein immer größerer Vorlauf bringt nicht immer mehr. Die Demo vergleicht verschiedene Vorläufe und zeigt, was sie an Tempo am Schiff bringen. Alle Anlagenwerte sind ausgedacht.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/vorab-auslagern-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Anlage", expanded=True):
    st.markdown(
        """
Drei Brücken **laden** ein Schiff, je Brücke 500 Container. Eine Brücke braucht je Container eine zufällige Zeit auf der **Schiffsseite** und 30 s für die
**Übergabe** an Land. Das Lager hat sechs Blöcke mit je einem **Stapelkran**; jeder Container hat einen zufällig gezogenen Platz in einem Block.
Alle Fahrzeuge bilden einen gemeinsamen Pool. Wird eines frei, bekommt es die Brücke mit den wenigsten Containern unterwegs (Regel aus dem ersten Stück) und
fährt leer zum Block des nächsten Containers dieser Brücke. Der Kran stellt den Container auf einen der **Übergabeplätze** des Blocks, das Fahrzeug nimmt
ihn dort auf und bringt ihn zur Brücke. Beim Laden darf eine Brücke höchstens vier Container voraus einem Fahrzeug zugeteilt haben (**Auftragsfenster**); Vorab-Aufträge des Krans kommen darüber hinaus.
Die Vier ist die Voreinstellung; unter „Mehr“ sind auch 6, 8 oder ohne Fenster wählbar. Mit Fenster 4 haben je Brücke höchstens vier Fahrzeuge gleichzeitig einen
Auftrag: Bei sechs Fahrzeugen je Brücke sind höchstens 12 der 18 Fahrzeuge beschäftigt.

**Die drei Bauarten** unterscheiden sich darin, wo der Container abgesetzt wird:

| Bauart | Übergabe am Block | Vorab möglich? |
|---|---|---|
| **ATT ohne Rahmen** | Der Kran setzt direkt auf das wartende Fahrzeug | nein: ohne Fahrzeug gibt es nichts, worauf er absetzen könnte |
| **ATT mit Übergaberahmen** | Der Kran stellt den Container auf einen Rahmen am Übergabeplatz; das Fahrzeug fährt unter den Rahmen und nimmt ihn mit | ja |
| **Straddle Carrier** | Der Kran stellt den Container auf den Boden des Übergabeplatzes; das Fahrzeug hebt ihn selbst auf | ja |

**Vorab-Auslagern (Vorlauf h).** Ohne Vorab entsteht der Kranauftrag erst mit der Zuteilung des Fahrzeugs. Mit **Vorlauf h** bekommt der Kran die Aufträge
für die nächsten h noch nicht zugeteilten Container jeder Brücke schon vorher und stellt die Container auf die Plätze, bevor ein Fahrzeug eintrifft; wird
ihm später ein Fahrzeug zugeteilt, übernimmt es den vorhandenen Auftrag. Aufträge mit zugeteiltem Fahrzeug gehen vor: Ein Vorab-Auftrag beginnt nur, wenn
auf dem Block kein anderer beginnen kann. Dass der Kran die nächsten Container kennt, setzt eine feste, bekannte Ladefolge voraus (im Modell gilt sie als
Stauplan, der nie umgeworfen wird). Die **Reserve r** (unter „Mehr“) hält Plätze für zugeteilte Aufträge frei: Ein Vorab-Auftrag beginnt nur, wenn mehr als r
Plätze des Blocks frei sind.

**Gemessen** wird der **Umschlag je Brückenstunde**: 500 Container geteilt durch die Stunden, bis die **letzte** Brücke fertig ist. Als Obergrenze steht daneben
die **Brückengrenze**: der Umschlag, den die Brücken allein aus ihren eigenen Zeiten schaffen würden, wenn nie eine auf ein Fahrzeug wartet.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Anlage")
    bauart = st.radio("Bauart", C.BAUARTEN, key="bauart", format_func=C.BAUART_NAME.get,
                      help="Vorab-Auslagern gibt es nur mit Rahmen oder beim Straddle; das ATT ohne Rahmen ist der Vergleichswert.")
    fahrzeuge = st.select_slider("Fahrzeuge je Brücke", C.FLOTTEN, key="fahrzeuge", help="Der Pool aller Fahrzeuge ist dreimal so groß.")
    plaetze = st.radio("Übergabeplätze je Block", C.PLAETZE, key="plaetze", horizontal=True)
    stillstand = st.toggle("Brückenstillstände", key="stillstand",
                           help="Bei 1 % der Container steht die Brücke zusätzlich, im Mittel 330 s (Häufigkeit und Dauer angenommen).")
    st.header("⏩ Vorab")
    vorab_a = st.select_slider("Vorlauf A", C.VORLAEUFE, key="vorab_a", help="Für so viele noch nicht zugeteilte Container je Brücke hat der Kran schon Aufträge.")
    vorab_b = st.select_slider("Vorlauf B (Vergleich)", C.VORLAEUFE, key="vorab_b",
                               help="Bekommt dieselben Container und dieselben Zeiten der Brücke. Gleiche Wahl wie A: nur ein Ergebnis.")
    with st.expander("Mehr"):
        reserve = st.select_slider("Reserve r", C.RESERVEN, key="reserve",
                                   help="Plätze je Block, die ein Auftrag ohne Fahrzeug freilassen muss. Ist r mindestens so groß wie die Zahl der Plätze, startet kein Vorab-Auftrag. "
                                        "Vorgerechnet nur bei Vorlauf 4 und 8.")
        fenster = st.select_slider("Auftragsfenster", C.FENSTER, key="fenster", format_func=C.FENSTER_NAME.get,
                                   help="Wie viele Container eine Brücke höchstens voraus einem Fahrzeug zugeteilt haben darf (Vorab-Aufträge des Krans kommen darüber hinaus). Größer als 4 kann den Lauf verklemmen; "
                                        "vorgerechnet nur ohne Vorab und mit 4 Plätzen.")
    st.markdown("**Containerliste dieses Laufs**")
    seed = st.number_input("Zufalls-Seed", *bounds("seed"), key="seed", step=1)
    st.button("🎲 Neue Containerlisten erzeugen", width="stretch", on_click=randomize_seed)
    st.caption("Ändert nur den einen Lauf (Draufsicht und Kennzahlen). Die Mittel und Experimente beruhen auf festen Zufalls-Seeds.")

sync_query_params({"bauart": bauart, "fahrzeuge": int(fahrzeuge), "plaetze": int(plaetze), "stillstand": bool(stillstand), "vorab_a": int(vorab_a),
                   "vorab_b": int(vorab_b), "reserve": int(reserve), "fenster": fenster, "seed": int(seed)})

daten = _vorgerechnet()
ha, hb = ev.vorlauf_zulaessig(bauart, int(vorab_a)), ev.vorlauf_zulaessig(bauart, int(vorab_b))
zwei = ha != hb
gezeigt = [ha, hb] if zwei else [ha]
if bauart == "ATT" and (int(vorab_a) or int(vorab_b)):
    st.info("Beim ATT ohne Rahmen gibt es kein Vorab-Auslagern: Der Vorlauf ist hier 0.")

with st.spinner("Läufe werden gerechnet …"):
    laeufe = {h: _lauf(bauart, int(fahrzeuge), int(plaetze), bool(stillstand), fenster, h, int(reserve), int(seed)) for h in gezeigt}


def _vorgerechnete_werte(h, feld="ganz"):
    """Werte aller Zufalls-Seeds für den eingestellten Fall, sonst None (nicht jede Kombination ist vorgerechnet)."""
    r = 0 if h == 0 else int(reserve)
    if not ev.vorhanden(daten, bauart, int(fahrzeuge), int(plaetze), bool(stillstand), h, r, fenster):
        return None
    return ev.werte(daten, bauart, int(fahrzeuge), int(plaetze), bool(stillstand), h, r, fenster, feld)


def _mittel(h, feld):
    w = _vorgerechnete_werte(h, feld)
    if w is None:
        return None
    return ev.mittel(ev.beendet(w)) if ev.beendet(w) else None


def _mittel_text(h, feld, einheit=""):
    m = _mittel(h, feld)
    return "Mittel: kein vorgerechneter Wert für diese Kombination" if m is None else "Mittel: %s%s" % (komma(m), einheit)


# --- Draufsicht ----------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🗺️ Draufsicht")
if zwei:
    welche = st.radio("Gezeigt wird", gezeigt, horizontal=True, key="draufsicht_lauf", format_func=lauf_text)
else:
    welche = ha
if laeufe[welche].szene:
    wann = ("die letzten 30 Minuten vor der Verklemmung" if laeufe[welche].verklemmt
            else "30 Minuten, beginnend %d Stunden nach Beginn des Laufs" % C.SZENE_AB_H)
    gleich = zwei and not any(laeufe[h].verklemmt for h in gezeigt)
    st.caption("%s; %sdieselbe Containerliste und dieselben Zeiten der Brücke. Die Draufsicht rechnet nichts, sie "
               "spielt das Protokoll des Laufs ab. Die Zähler darin gelten nur für diesen Ausschnitt. Ein Container, der auf einem Übergabeplatz liegt, "
               "bevor sein Fahrzeug da ist, wurde früh ausgelagert; mit Vorab auch, bevor ihm ein Fahrzeug zugeteilt ist."
               % (wann, "für beide Läufe derselbe Zeitpunkt, " if gleich else ""))
    st.iframe(tk_szene.seite([("%s, %d Fahrzeuge je Brücke" % (lauf_text(welche), fahrzeuge), laeufe[welche].szene)], dunkles_design()), height="content")
else:
    st.warning("Keine Draufsicht für diesen Lauf.")

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
st.caption("Große Zahl: der eine Lauf mit dem eingestellten Zufalls-Seed. Darunter: Mittel über %d vorgerechnete Läufe mit festen Zufalls-Seeds."
           % len(C.MESS_SEEDS))

a, b = laeufe[ha], laeufe[hb] if zwei else None
spalten = st.columns(len(gezeigt))
for spalte, h in zip(spalten, gezeigt):
    lauf = laeufe[h]
    with spalte:
        st.markdown("**%s: %s**" % ("A" if h == ha else "B", lauf_text(h)))
        if lauf.verklemmt:
            st.error("Verklemmt nach %s h." % komma(lauf.stand_ms / 3_600_000))
            continue
        w = lauf.werte
        ref = b if (zwei and h == ha and not b.verklemmt) else None
        m1, m2 = st.columns(2)
        m3, m4 = st.columns(2)
        m1.metric("Umschlag je Brückenstunde", komma(w["ganz"]),
                  delta=("%s %% gegen B" % ev.vorzeichen(100 * (w["ganz"] / ref.werte["ganz"] - 1))) if ref else None,
                  help="500 Container je Brücke geteilt durch die Stunden, bis die letzte Brücke fertig ist.")
        m1.caption(_mittel_text(h, "ganz"))
        m2.metric("Letzte Brücke fertig nach", "%s h" % komma(max(z[-1] for z in lauf.fertigzeiten) / 3_600_000))
        m2.caption("Erste fertig nach %s h" % komma(min(z[-1] for z in lauf.fertigzeiten) / 3_600_000))
        m3.metric("Wartezeit des Fahrzeugs am Block", "%s s" % komma(w["warten"]),
                  help="Vom Eintreffen des Fahrzeugs am Block, bis sein Container bereit ist (Rahmen, Straddle: Beginn der Aufnahme; ATT ohne Rahmen: der Kran hat ihn aufgesetzt), Mittel über alle Container.")
        m3.caption(_mittel_text(h, "warten", " s"))
        m4.metric("Container lag schon am Block", "%s %%" % komma(100 * w["lag"], 0), help="Anteil der Container, die beim Eintreffen des Fahrzeugs schon auf einem Übergabeplatz lagen.")
        m4.caption("Mittel: %s" % ("kein vorgerechneter Wert für diese Kombination" if _mittel(h, "lag") is None else "%s %%" % komma(100 * _mittel(h, "lag"), 0)))
        st.caption("Größte gleichzeitige Belegung der Übergabeplätze eines Blocks: %d von %d" % (w["belegt"], plaetze))

art_einzel, text_einzel = ev.verdict_einzel(lauf_text(ha), a, lauf_text(hb) if zwei else None, b)
getattr(st, art_einzel)(text_einzel)
text_paar = None
if zwei:
    wa, wb = _vorgerechnete_werte(ha), _vorgerechnete_werte(hb)
    if wa is None or wb is None:
        st.info("Für diese Kombination aus Reserve, Auftragsfenster und Vorlauf gibt es keine vorgerechneten Mittelwerte; verglichen wird nur dieser eine Lauf.")
    else:
        art_paar, text_paar = ev.verdict_paar(lauf_text(ha), lauf_text(hb), wa, wb)
        getattr(st, art_paar)(text_paar)

kennzahlen = []
for h in gezeigt:
    lauf = laeufe[h]
    kennzahlen.append((lauf_text(h), "verklemmt nach %s h" % komma(lauf.stand_ms / 3_600_000) if lauf.verklemmt else
                       "%s Container je Brückenstunde, letzte Brücke fertig nach %s h, Wartezeit am Block %s s"
                       % (komma(lauf.werte["ganz"]), komma(max(z[-1] for z in lauf.fertigzeiten) / 3_600_000), komma(lauf.werte["warten"]))))
einstellungen = [("Bauart", C.BAUART_NAME[bauart]), ("Fahrzeuge je Brücke", int(fahrzeuge)), ("Übergabeplätze je Block", int(plaetze)),
                 ("Brückenstillstände", "an" if stillstand else "aus"), ("Reserve", int(reserve)), ("Auftragsfenster", C.FENSTER_NAME[fenster]),
                 ("Zufalls-Seed", int(seed))]
st.download_button("📄 Bericht als PDF", data=bericht("Vorab-Auslagern am Kai", einstellungen, kennzahlen, [t for t in (text_einzel, text_paar) if t]),
                   file_name="vorab_auslagern_am_kai.pdf", mime="application/pdf", on_click="ignore")

st.markdown("---")

lage = "%s je Block, Stillstände %s" % (ev.plaetze_text(int(plaetze)), "an" if stillstand else "aus")
BAUARTEN2 = C.VORAB_BAUARTEN


def _m(bauart_, fz, h, r=0, fenster_=C.FENSTER_STANDARD, plaetze_=None, feld="ganz"):
    """Mittel über die beendeten Läufe eines vorgerechneten Falls; None, wenn kein Lauf beendet ist."""
    w = ev.beendet(ev.werte(daten, bauart_, fz, plaetze if plaetze_ is None else plaetze_, bool(stillstand), h, r, fenster_, feld))
    return ev.mittel(w) if w else None


def _k(x, stellen=1, einheit=""):
    """Zahl mit Komma; „–“, wenn in dem Fall kein Lauf beendet ist (alle verklemmt)."""
    return "–" if x is None else komma(x, stellen) + einheit


def _tabelle(kopf, zeilen):
    return "\n".join(["| %s |" % " | ".join(kopf), "|%s|" % "|".join("---" for _ in kopf)] + ["| %s |" % " | ".join(z) for z in zeilen])


# --- Hinweis auf verklemmte Läufe in den Mitteln -----------------------------------------------------------------------------------------------

_steckt = [(bt, f, h, ev.verklemmt(ev.werte(daten, bt, f, int(plaetze), bool(stillstand), h, 0))) for bt in BAUARTEN2 for f in C.FLOTTEN for h in C.VORLAEUFE]
_steckt = [t for t in _steckt if t[3]]
if _steckt:
    st.warning("**Bei %s je Block verklemmen in den vorgerechneten Läufen (Reserve 0, Auftragsfenster 4) einige Läufe:** %s. Die Mittel unten sind dann "
               "nur Mittel der Läufe, die durchkamen; Gewinne mit Stern vergleichen nur die Zufalls-Seeds, in denen beide Läufe durchkamen, und zählen nie als deutlich. "
               "Mit Reserve 1 oder 2 war in den vorgerechneten Läufen keiner verklemmt; ist die Reserve mindestens so groß wie die Plätze, startet kein Vorab-Auftrag (Abschnitt „Muss man Plätze freihalten?“)."
               % (ev.plaetze_text(int(plaetze), dativ=True), "; ".join("%s, %d Fahrzeuge, Vorlauf %d: %d von %d Läufen" % (C.BAUART_KURZ[bt], f, h, z, len(C.MESS_SEEDS)) for bt, f, h, z in _steckt)))

# --- Experiment 1 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Wie viel bringt Vorab?")
st.caption("Umschlag je Brückenstunde über dem Vorlauf h, je Fahrzeugzahl eine Linie; Reserve 0, Auftragsfenster 4, %s. Mittel über %d Zufalls-Seeds; "
           "die gestrichelte Linie ist die Brückengrenze." % (lage, len(C.MESS_SEEDS)))
je1 = {bt: {f: {h: _m(bt, f, h) for h in C.VORLAEUFE} for f in C.FLOTTEN} for bt in BAUARTEN2}
g_mittel = ev.mittel(ev.grenze(daten, bool(stillstand)))
st.plotly_chart(vis.umschlag_ueber_vorlauf(je1, g_mittel), width="stretch", key="vorlauf")
h_ref = int(vorab_a) if ev.vorlauf_zulaessig(bauart, int(vorab_a)) else 2
h_ref = h_ref if h_ref in C.VORLAEUFE and h_ref else 2
je_ref = {(bt, f): ev.gewinn(daten, bt, f, int(plaetze), bool(stillstand), h_ref) for bt in BAUARTEN2 for f in C.FLOTTEN}
art, text = ev.verdict_vorab(je_ref, h_ref)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Spart Vorab Fahrzeuge?")
st.caption("Umschlag je Brückenstunde (Mittel über %d Zufalls-Seeds), %s. Fett: mit weniger Fahrzeugen als die größte Flotte mindestens %d %% von deren Wert "
           "ohne Vorab." % (len(C.MESS_SEEDS), lage, round(100 * C.FAHRZEUGE_GLEICH)))
att_zeile = [_k(ev.mittel_beendet(ev.werte(daten, "ATT", f, int(plaetze), bool(stillstand)))) for f in C.FLOTTEN]
st.markdown("**Ohne Vorab, je Bauart**\n\n" + _tabelle(["Bauart"] + ["%d Fahrzeuge" % f for f in C.FLOTTEN],
                                                        [[C.BAUART_NAME["ATT"]] + att_zeile] +
                                                        [[C.BAUART_NAME[bt]] + [_k(_m(bt, f, 0)) for f in C.FLOTTEN] for bt in BAUARTEN2]))
je2 = {}
for bt in BAUARTEN2:
    ziel = _m(bt, max(C.FLOTTEN), 0)
    tab = {(f, h): _m(bt, f, h) for f in C.FLOTTEN for h in C.VORLAEUFE}
    je2[bt] = (ziel, tab)
    zeilen = []
    for f in C.FLOTTEN:
        zellen = []
        for h in C.VORLAEUFE:
            text_zelle = _k(tab[(f, h)])
            hell = h > 0 and f < max(C.FLOTTEN) and tab[(f, h)] is not None and ziel is not None and tab[(f, h)] >= C.FAHRZEUGE_GLEICH * ziel
            zellen.append("**%s**" % text_zelle if hell else text_zelle)
        zeilen.append(["%d" % f] + zellen)
    st.markdown("**%s, Vorlauf h**\n\n" % C.BAUART_NAME[bt] + _tabelle(["Fahrzeuge je Brücke"] + ["h = %d" % h for h in C.VORLAEUFE], zeilen))
art, text = ev.verdict_fahrzeuge(je2)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Wo hört es auf?")
st.caption("Gewinn gegen ohne Vorab in Prozent über dem Vorlauf; darunter, was sich am Block ändert (Fahrzeuge je Brücke: %d, %s)." % (fahrzeuge, lage))
je3 = {bt: {f: {h: None if je1[bt][f][h] is None or je1[bt][f][0] is None else 100 * (je1[bt][f][h] / je1[bt][f][0] - 1) for h in C.VORLAEUFE if h}
             for f in C.FLOTTEN} for bt in BAUARTEN2}
st.plotly_chart(vis.gewinn_ueber_vorlauf(je3), width="stretch", key="gewinn")
for bt in BAUARTEN2:
    zeilen = []
    for h in C.VORLAEUFE:
        m_h, m_0, lag = _m(bt, int(fahrzeuge), h), _m(bt, int(fahrzeuge), 0), _m(bt, int(fahrzeuge), h, feld="lag")
        zeilen.append([str(h), _k(m_h), "%s %%" % ev.vorzeichen(100 * (m_h / m_0 - 1)) if h and m_h is not None and m_0 is not None else "–",
                       "–" if lag is None else "%s %%" % komma(100 * lag, 0), _k(_m(bt, int(fahrzeuge), h, feld="warten"), 0, " s"),
                       _k(_m(bt, int(fahrzeuge), h, feld="belegt"))])
    st.markdown("**%s**\n\n" % C.BAUART_NAME[bt] + _tabelle(["Vorlauf h", "Umschlag", "Gewinn", "Container lag schon am Block", "Wartezeit am Block",
                                                              "größte Belegung im Mittel (von %d)" % plaetze], zeilen))
je_grenze = {bt: ({h: ev.mittel([je1[bt][f][h] for f in C.FLOTTEN]) for h in C.VORLAEUFE}, g_mittel) for bt in BAUARTEN2}
art, text = ev.verdict_grenze(je_grenze)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 4 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Fenster oder Vorab?")
st.markdown(
    "Auch ein **größeres Auftragsfenster** lässt den Kran früher arbeiten, denn Container werden früher bestellt. Nach der Regel des Modells hält es aber Fahrzeuge, Spuren und Plätze "
    "früher belegt (nicht gemessen). Hier: %d Fahrzeuge je Brücke, 4 Übergabeplätze, Stillstände %s, ohne Vorab gegen Vorlauf 4 mit dem Fenster 4. Mittel der beendeten Läufe; "
    "verklemmte stehen daneben." % (fahrzeuge, "an" if stillstand else "aus")
)
n = len(C.MESS_SEEDS)
je4 = {}
for bt in BAUARTEN2:
    zeilen = []
    for name, h, w in [("Fenster 4, ohne Vorab (Ausgangspunkt)", 0, "4")] + [("%s, ohne Vorab" % C.FENSTER_NAME[w_], 0, w_) for w_ in C.FENSTER_GROESSER] + \
            [("Fenster 4, Vorlauf 4", 4, "4")]:
        roh = ev.werte(daten, bt, int(fahrzeuge), C.PLAETZE_FENSTER, bool(stillstand), h, 0, w)
        m = ev.mittel(ev.beendet(roh)) if ev.beendet(roh) else None
        je4["%s: %s" % (C.BAUART_KURZ[bt], name)] = (m, ev.verklemmt(roh))
        zeilen.append([name, "–" if m is None else komma(m), "%d von %d" % (ev.verklemmt(roh), n)])
    st.markdown("**%s**\n\n" % C.BAUART_NAME[bt] + _tabelle(["Einstellung", "Umschlag je Brückenstunde", "verklemmte Läufe"], zeilen))
art, text = ev.verdict_fenster(je4, n)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 5 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Muss man Plätze freihalten?")
st.caption("Die Reserve r hält Plätze für zugeteilte Aufträge frei. Umschlag je Brückenstunde und verklemmte Läufe bei Vorlauf 4 und 8; %d Fahrzeuge je Brücke, %s."
           % (fahrzeuge, lage))
je5, summe = {}, {}
for bt in BAUARTEN2:
    zeilen = []
    for r in C.RESERVEN:
        zellen = []
        for h in C.RESERVE_MIT_H:
            roh = ev.werte(daten, bt, int(fahrzeuge), int(plaetze), bool(stillstand), h, r)
            m = ev.mittel(ev.beendet(roh)) if ev.beendet(roh) else None
            summe.setdefault((h, r), []).append((m, ev.verklemmt(roh)))
            zellen.append("%s (verklemmt: %d)" % ("–" if m is None else komma(m), ev.verklemmt(roh)))
        zeilen.append(["r = %d" % r] + zellen)
    st.markdown("**%s**\n\n" % C.BAUART_NAME[bt] + _tabelle(["Reserve"] + ["Vorlauf %d" % h for h in C.RESERVE_MIT_H], zeilen))
for k, liste in summe.items():
    je5[k] = (ev.mittel([m for m, _ in liste]) if all(m is not None for m, _ in liste) else None, sum(z for _, z in liste))
art, text = ev.verdict_reserve(je5, n)
getattr(st, art)(text)
st.caption("Bei 1 oder 2 Plätzen je Block verklemmt in den vorgerechneten Läufen (Auftragsfenster 4) ohne Reserve nur der Straddle Carrier mit 2 Fahrzeugen je Brücke (links wählbar). Ist die Reserve mindestens so groß "
           "wie die Plätze, startet kein Vorab-Auftrag, der Umschlag liegt dann nahe dem ohne Vorab; Einzelheiten in der README.")

st.markdown("---")

# --- Experiment 6 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Alle Einstellungen")
st.caption("Gewinn gegen ohne Vorab in Prozent, %s. Fett: deutlich (mindestens %d %% und mindestens %d Standardfehler). Ein Stern: mindestens ein Lauf ist verklemmt; verglichen sind nur die Zufalls-Seeds, in denen beide durchkamen, und das gilt nie als deutlich." % (lage, C.DEUTLICH_PROZENT, C.DEUTLICH_SE))
zeilen, je6 = [], {}
for bt in BAUARTEN2:
    for f in C.FLOTTEN:
        zellen = []
        for h in C.VORLAEUFE[1:]:
            v = ev.gewinn(daten, bt, f, int(plaetze), bool(stillstand), h)
            zellen.append(ev.gewinn_text(v, fett=True))
            if h == h_ref:
                je6[(bt, f)] = v
        zeilen.append(["%s, %d Fahrzeuge" % (C.BAUART_KURZ[bt], f), _k(_m(bt, f, 0))] + zellen)
st.markdown(_tabelle(["Bauart, Fahrzeuge je Brücke", "ohne Vorab (Container je Brückenstunde)"] + ["h = %d" % h for h in C.VORLAEUFE[1:]], zeilen))
art, text = ev.verdict_alle(je6, h_ref)
getattr(st, art)(text)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Was das Modell annimmt oder weglässt | Was daraus folgt |
|---|---|
| **Keine Betriebsdaten:** Zeiten, Wege und Häufigkeiten sind angenommen | Die Zahlen zeigen, wie sich dieses Modell verhält, nicht was ein bestimmtes Terminal leistet. Eine Quelle zur Wirkung des Vorab-Auslagerns habe ich nicht gefunden. |
| **Der Ausgangspunkt ist einfach:** Ohne Vorab beginnt der Kran erst mit der Zuteilung des Fahrzeugs | Wie weit reale Terminals dem Kran schon Aufträge im Voraus geben, ist hier nicht untersucht. Der Gewinn hier ist der Wert einer Vorausschau des Krans gegenüber diesem einfachen Ausgangspunkt, nicht gegenüber der heutigen Praxis. |
| **Die Ladefolge ist bekannt und fest** (Stauplan, der nie umgeworfen wird) | Ändert sich die Folge, sind vorab ausgelagerte Container im Weg; das ist nicht untersucht. |
| **Nur Laden, nur Rahmen und Straddle** | Das Modell kennt Vorab nur beim Laden. Für ein ATT ohne Rahmen ist nicht gemessen, ob der Kran den Container schon an die Übergabezone holen und dort warten sollte. |
| **Eine kleine Anlage:** 3 Brücken, 6 Blöcke, ein Stapelkran je Block | Ob der Gewinn in größeren Anlagen größer oder kleiner ist, ist nicht untersucht. |
| **Regeln fest:** Fahrzeuge nach Zählen (erstes Stück), Stapelkran nimmt den am längsten wartenden Auftrag, Aufträge mit Fahrzeug gehen vor | Andere Regeln, auch die aus dem zweiten Stück, sind mit Vorab nicht untersucht. |
| **Kein Verkehr, keine Navigation:** Fahrzeuge fahren durcheinander hindurch | Nur ein pauschaler Zeitfaktor, wie in den ersten Stücken. |
| **Der Befund „keine Verklemmung“** gilt für 4 und 8 Plätze, Fenster 4 und die gerechneten Läufe | Bei 1 oder 2 Plätzen verklemmt ohne Reserve der Straddle mit 2 Fahrzeugen je Brücke (in den vorgerechneten Läufen; eine frühere Suche prüfte nur 2 und 6 Fahrzeuge). Für 3 und 4 Fahrzeuge zeigen die vorgerechneten Läufe keine Verklemmung, mehr nicht. Bewiesen ist nichts; eine andere Kranregel könnte das ändern. |
| **Keine Landseite, kein anderer Kranauftrag:** Der Kran hat beim Laden nur diese Aufträge | Die Zeit, die Vorab nutzt, ist im Modell sonst leer; mit anderer Kranarbeit kann der Gewinn kleiner ausfallen. |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/vorab-auslagern-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind Brücken, die Container laden, ein Stapelkran je Lagerblock und ein gemeinsamer Pool von Fahrzeugen. Gesucht ist, wie sich der Umschlag je Brückenstunde mit dem Vorlauf ändert.

| Symbol | Bedeutung |
|---|---|
| $U$ | Umschlag je Brückenstunde: 500 Container geteilt durch die Stunden, bis die letzte Brücke fertig ist |
| $b$, $T_b$ | eine Brücke bzw. der Zeitpunkt, zu dem Brücke $b$ ihren 500. Container fertig hat |
| $3600\,\text{s}$ | eine Stunde in Sekunden |
| $h$ | Vorlauf: Zahl der noch nicht zugeteilten Container je Brücke, für die schon ein Kranauftrag besteht |
| $z_b$ | Zahl der Container von Brücke $b$, denen schon ein Fahrzeug zugeteilt ist |
| $r$ | Reserve: ein Auftrag ohne Fahrzeug beginnt nur, wenn mehr als $r$ Übergabeplätze des Blocks frei sind |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/vorab-auslagern-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
Dies ist eine Skizze; sie nennt die wesentlichen Werte, nicht jede Ablaufregel. Zeit läuft ereignisgesteuert in ganzen Millisekunden. Anlage, Fahrzeiten,
Brücke, Block und Stapelkran sind die des ersten Stücks mit dessen Standardwerten.

**Zeiten an der Brücke:** je Container 10 s fest plus eine lognormalverteilte Zeit (Mittel 50 s, Variationskoeffizient 0,4) auf der Schiffsseite und 30 s Übergabe; mit Stillständen
zusätzlich bei 1 % der Container eine exponentialverteilte Zeit mit Mittel 330 s.

**Maß:** Mit $T_b$ als Zeitpunkt, zu dem Brücke $b$ ihren 500. Container fertig hat, ist der Umschlag je Brückenstunde

$$U = \frac{500}{\max_b T_b / 3600\,\text{s}}$$

**Brückengrenze:** dasselbe Maß mit den Fertigzeiten, die allein aus den gezogenen Dauern der Schiffsseite und der Übergabe folgen, wenn keine Brücke wartet.

**Vorab-Auslagern:** Für die Brücke $b$ mit $z_b$ schon zugeteilten Containern bestehen Kranaufträge für die Container $z_b, \dots, z_b + h - 1$. Ein Auftrag ohne
Fahrzeug beginnt nur, wenn auf dem Block kein Auftrag mit Fahrzeug beginnen kann und mehr als $r$ Übergabeplätze frei sind. Mit $h = 0$ ist der Lauf bitgleich dem
Ablauf der ersten Stücke.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
