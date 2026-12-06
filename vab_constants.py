"""Konstanten: Reglerwerte, feste Anlage, Raster der vorgerechneten Werte, Messung und Presets."""

import tk_anlage as an

# Feste Anlage (nur für sie gilt die Messung)
N_BRUECKEN, N_CONTAINER = 3, 500

# Bauart: der Baustein gibt es nur bei Rahmen und Straddle; das ATT ohne Rahmen steht als Vergleichswert da
BAUARTEN = (an.RAHMEN, an.STRADDLE, an.ATT)
VORAB_BAUARTEN = (an.RAHMEN, an.STRADDLE)
BAUART_NAME = {an.RAHMEN: "ATT mit Übergaberahmen", an.STRADDLE: "Straddle Carrier", an.ATT: "ATT ohne Rahmen"}
BAUART_KURZ = {an.RAHMEN: "Rahmen", an.STRADDLE: "Straddle", an.ATT: "ATT"}
BAUART_FARBE = {an.RAHMEN: "#c4652f", an.STRADDLE: "#1f7a6d", an.ATT: "#7f7f7f"}

FLOTTEN = (2, 3, 4, 6)                                 # Fahrzeuge je Brücke
PLAETZE = (1, 2, 4, 8)                                     # Übergabeplätze je Block
VORLAEUFE = (0, 1, 2, 4, 8, 16)                        # Vorlauf h
RESERVEN = (0, 1, 2)                                   # Reserve r
RESERVE_MIT_H = (4, 8)                                 # nur dort sind r = 1 und r = 2 vorgerechnet
FENSTER = ("4", "6", "8", "ohne")                      # Auftragsfenster W; Schlüssel der Seite
FENSTER_WERT = {"4": 4, "6": 6, "8": 8, "ohne": None}
FENSTER_NAME = {"4": "Fenster 4", "6": "Fenster 6", "8": "Fenster 8", "ohne": "ohne Fenster"}
FENSTER_GROESSER = ("6", "8", "ohne")                  # nur mit h = 0, 4 Plätzen und r = 0 vorgerechnet
FENSTER_STANDARD, PLAETZE_FENSTER = "4", 4

# Messung
MESS_SEEDS = tuple(range(8000, 8050))
SEED_MAX, DEFAULT_SEED = 999999, 201
DEUTLICH_PROZENT, DEUTLICH_SE = 2.0, 2.0               # „deutlich“: beides erreicht
FAHRZEUGE_GLEICH = 0.99                                # „so viel wie“: mindestens 99 % des Vergleichswerts
SZENE_AB_H = 4                                         # die Draufsicht beginnt zu diesem Zeitpunkt
SZENE_VERKLEMMT_S = 1800                               # bei einem verklemmten Lauf: die letzten 30 Minuten vor dem Stand

FARBE_GRENZE = "#7f7f7f"
FLOTTE_FARBE = {2: "#4c78a8", 3: "#72b7b2", 4: "#e45756", 6: "#54a24b"}

# Presets: Werte wie die Regler; fehlende Regler bedeuten Standard (Zahlen in den Hilfetexten: Mittel über 50 Zufalls-Seeds, tests/test_claims.py)
PRESETS = {
    "Mit Vorab": {"bauart": "RAHMEN", "fahrzeuge": 2, "vorab_a": 2, "vorab_b": 0},
    "Genug Fahrzeuge": {"bauart": "RAHMEN", "fahrzeuge": 6, "vorab_a": 2, "vorab_b": 0},
    "Wie weit voraus?": {"bauart": "RAHMEN", "fahrzeuge": 4, "vorab_a": 8, "vorab_b": 2},
    "Größeres Fenster": {"bauart": "STRADDLE", "fahrzeuge": 4, "vorab_a": 0, "vorab_b": 0, "fenster": "8"},
}
PRESET_HELP = {
    "Mit Vorab": "Rahmen-ATT, 2 Fahrzeuge je Brücke, 4 Plätze, ohne Stillstände (Mittel über 50 Zufalls-Seeds): Mit Vorlauf 2 schafft die Anlage 28,8 statt 21,6 "
                 "Container je Brückenstunde (+33,4 %); das Fahrzeug wartet am Block 47 s statt 154 s. Links Vorlauf 2, rechts ohne Vorab.",
    "Genug Fahrzeuge": "Rahmen-ATT, 6 Fahrzeuge je Brücke, 4 Plätze, ohne Stillstände (Mittel über 50 Zufalls-Seeds): Mehr Fahrzeuge ändern hier ohne Vorab nichts mehr "
                       "(ohne Vorab 28,9 wie mit 4), und Vorab hilft trotzdem: Vorlauf 2 schafft im Mittel 32,3 (+11,8 %). Das Fahrzeug wartet am Block 100 s statt 213 s.",
    "Wie weit voraus?": "Rahmen-ATT, 4 Fahrzeuge je Brücke, 4 Plätze, ohne Stillstände (Mittel über 50 Zufalls-Seeds): Vorlauf 2 schafft im Mittel 32,3, Vorlauf 8 schafft 35,4. "
                        "Vorlauf 16 ist bei 4 Plätzen nicht erkennbar besser (35,4; im Mittel −0,1 % gegen Vorlauf 8).",
    "Größeres Fenster": "Straddle Carrier, 4 Fahrzeuge je Brücke, 4 Plätze, ohne Stillstände, ohne Vorab (Mittel über 50 Zufalls-Seeds): Mit Fenster 4 schafft die Anlage im Mittel 28,5. "
                        "Mit Fenster 8 verklemmt sie in 50 von 50 Läufen der Messung; auch der eine Lauf hier bleibt stehen.",
}
