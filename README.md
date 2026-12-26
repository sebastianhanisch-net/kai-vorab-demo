# Vorab auslagern: Der Stapelkran arbeitet voraus – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-kai-vorab-demo.streamlit.app/)**

Drittes Stück der Reihe zum Containerterminal, nach [Wie viele Fahrzeuge braucht eine Brücke?](https://sebastianhanisch-kai-entkopplung-demo.streamlit.app/)
und [Zählen oder rechnen](https://sebastianhanisch-kai-zuteilung-demo.streamlit.app/). Beim Laden holt der Stapelkran einen Container aus dem
Stapel und stellt ihn auf einen Übergabeplatz, von dem ein Fahrzeug ihn zur Containerbrücke bringt. Im Modell beginnt der Kran erst, wenn dem
Container ein Fahrzeug zugeteilt ist; das Fahrzeug steht dann oft am Block und wartet. Die Demo prüft, ob es hilft, Container **vorab**
auszulagern, schon bevor ein Fahrzeug da ist, und wie weit im Voraus.

**Alle Anlagenwerte sind angenommen. Das Modell ist nicht validiert; nichts davon ist an einem Terminal gemessen.** Die Zahlen zeigen, wie sich
dieses Modell verhält.

## Warum dieses Problem

Ohne Vorab ist die Reihenfolge fest: erst Fahrzeug zuteilen, dann auslagern. Mit Vorab arbeitet der Kran Container ab, die bald gebraucht werden, und
nutzt damit Kranzeit, die im Modell sonst leer ist. Dafür belegen die Container Übergabeplätze, und Vorab-Aufträge und Aufträge mit Fahrzeug
konkurrieren um Kran und Plätze.
Die Demo zeigt, wie viel das im Modell bringt, wo es aufhört und was es kostet, Plätze freizuhalten.

## Modell

Drei Brücken, sechs Blöcke mit je einem Stapelkran, je Brücke 500 Container, ein gemeinsamer Pool von Fahrzeugen; nur Laden. Anlage, Zeiten und Abläufe
sind die des ersten Stücks mit dessen Standardwerten; die Zahl der Übergabeplätze je Block ist wählbar (1, 2, 4 oder 8). Fahrzeuge werden nach der Zählregel zugeteilt (Brücke mit den wenigsten Containern unterwegs).
Beim Laden darf eine Brücke höchstens 4 Container voraus einem Fahrzeug zugeteilt haben (Auftragsfenster); Vorab-Aufträge des Krans kommen darüber hinaus.
Die 4 ist die Voreinstellung; in der App sind unter „Mehr“ auch 6, 8 oder ohne Fenster wählbar.
Mit Fenster 4 haben je Brücke höchstens 4 Fahrzeuge gleichzeitig einen Auftrag: Bei 6 Fahrzeugen je Brücke sind höchstens 12 der 18 Fahrzeuge beschäftigt.

**Zeiten an der Brücke:** Je Container eine Zeit auf der Schiffsseite (10 s fest plus eine lognormalverteilte Zeit mit Mittel 50 s und Variationskoeffizient 0,4) und 30 s Übergabe
an Land. Mit Brückenstillständen steht die Brücke bei 1 % der Container zusätzlich, exponentialverteilt mit Mittel 330 s. Alle Werte sind angenommen.

| Bauart | Übergabe am Block | Vorab möglich? |
|---|---|---|
| ATT ohne Rahmen | Der Kran setzt direkt auf das wartende Fahrzeug | nein |
| ATT mit Übergaberahmen | Der Kran stellt den Container auf einen Rahmen am Übergabeplatz; das Fahrzeug fährt darunter und nimmt ihn mit | ja |
| Straddle Carrier | Der Kran stellt den Container auf den Boden des Übergabeplatzes; das Fahrzeug hebt ihn selbst auf | ja |

**Vorlauf h:** Der Kran bekommt die Aufträge für die nächsten h noch nicht zugeteilten Container jeder Brücke schon vorher. Wird dem Container später ein
Fahrzeug zugeteilt, übernimmt es den vorhandenen Auftrag. Mit h = 0 ist der Lauf gleich dem aus den ersten Stücken (`tests/test_kern_vorab.py`).
**Vorrang:** Ein Vorab-Auftrag beginnt nur, wenn auf dem Block kein Auftrag mit zugeteiltem Fahrzeug beginnen kann.
**Reserve r:** Ein Vorab-Auftrag beginnt nur, wenn mehr als r Übergabeplätze des Blocks frei sind.

**Voraussetzung:** Die Ladefolge ist bekannt und fest; der Kran kennt die nächsten Container. Der Ausgangspunkt ohne Vorab ist einfach gewählt; ob reale
Terminals so arbeiten, ist nicht untersucht (siehe Grenzen).

**Hauptmaß:** Umschlag je Brückenstunde = 500 Container geteilt durch die Stunden, bis die letzte Brücke fertig ist. Als Obergrenze gilt die
Brückengrenze (39,6 / 37,8 Container je Brückenstunde ohne / mit Stillständen, Mittel über die Zufalls-Seeds): dasselbe Maß, wenn nie eine Brücke wartet.

## Befunde (gemessen im Modell)

Mittel über 50 Zufalls-Seeds (8000 bis 8049), gepaart: Alle Vorlaufwerte bekommen dieselben Container und Brückenzeiten. „Deutlich“ heißt: mindestens 2 %
Unterschied und mindestens 2 Standardfehler. Wo zwei Zahlen stehen: ohne / mit Brückenstillständen. Reserve 0, Auftragsfenster 4, 4 Übergabeplätze je Block.

**Umschlag je Brückenstunde ohne Vorab und Gewinn mit Vorlauf h in Prozent**

| Bauart, Fahrzeuge je Brücke | ohne Vorab | h = 1 | h = 2 | h = 4 | h = 8 | h = 16 |
|---|---|---|---|---|---|---|
| Rahmen, 2 | 21,6 / 21,3 | +20,7 / +20,8 | +33,4 / +32,7 | +47,2 / +46,1 | +53,7 / +51,2 | +53,1 / +50,6 |
| Rahmen, 3 | 26,2 / 25,7 | +10,5 / +10,5 | +18,1 / +17,9 | +27,4 / +26,7 | +32,8 / +30,9 | +32,6 / +30,7 |
| Rahmen, 4 | 28,9 / 28,4 | +6,9 / +6,6 | +11,8 / +11,3 | +18,7 / +17,7 | +22,4 / +21,0 | +22,3 / +20,8 |
| Rahmen, 6 | 28,9 / 28,4 | +6,9 / +6,6 | +11,8 / +11,3 | +18,7 / +17,7 | +22,5 / +20,9 | +22,4 / +20,8 |
| Straddle, 2 | 23,0 / 22,9 | +23,9 / +23,7 | +36,5 / +34,6 | +47,6 / +44,9 | +53,3 / +49,5 | +53,0 / +49,2 |
| Straddle, 3 | 28,2 / 27,8 | +8,4 / +8,0 | +13,6 / +13,3 | +20,9 / +20,0 | +25,1 / +23,5 | +24,9 / +23,3 |
| Straddle, 4 | 28,5 / 28,0 | +7,4 / +7,2 | +12,5 / +12,4 | +19,8 / +19,0 | +24,1 / +22,3 | +24,0 / +22,4 |
| Straddle, 6 | 28,5 / 28,0 | +7,4 / +7,2 | +12,5 / +12,4 | +19,9 / +19,1 | +23,8 / +22,2 | +23,9 / +22,2 |

* **Vorab liegt in allen 32 Einstellungen** (2 Bauarten × 4 Fahrzeugzahlen × 2 Platzzahlen × ohne/mit Stillständen) mit dem besten Vorlauf aus 1, 2, 4,
  8 und 16 deutlich über dem Umschlag ohne Vorab: im Mittel +35,4 %, am wenigsten +20,9 %, am meisten +65,0 % (bester Vorlauf je Einstellung, auf denselben Zufalls-Seeds gewählt). Jeder einzelne Wert der Tabelle
  ist deutlich.
* **Der Gewinn ist bei 2 Fahrzeugen je Brücke größer als bei 6**, nicht umgekehrt (vor der Messung war das Gegenteil erwartet worden): Wo die
  Fahrzeuge knapp sind, bringt Vorab am meisten.
* **Ohne Vorab liegen die Bauarten bei 4 und 6 Fahrzeugen je Brücke und 4 Plätzen nah beieinander:** mit 4 und mit 6 Fahrzeugen je Brücke 28,9 / 28,5 / 28,5 (Rahmen / Straddle / ATT ohne Rahmen,
  ohne Stillstände); Straddle und ATT liegen dabei 1,5 bis 1,7 % unter dem Rahmen (ohne und mit Stillstände). Bei 2 und 3 Fahrzeugen je Brücke liegt der Straddle 6 bis 8 % über dem Rahmen.

**Wo hört es auf?** Umschlag als Anteil der Brückengrenze, Mittel über die Fahrzeugzahlen und beide Stillstandsstufen:

| Bauart, Plätze | h = 0 | h = 1 | h = 2 | h = 4 | h = 8 | h = 16 |
|---|---|---|---|---|---|---|
| Rahmen, 4 Plätze | 68 % | 75 % | 80 % | 85 % | 88 % | 88 % |
| Rahmen, 8 Plätze | 68 % | 75 % | 80 % | 86 % | 91 % | 94 % |
| Straddle, 4 Plätze | 69 % | 77 % | 82 % | 87 % | 90 % | 90 % |
| Straddle, 8 Plätze | 69 % | 77 % | 82 % | 87 % | 93 % | 95 % |

Bei 4 und 6 Fahrzeugen je Brücke und 4 Plätzen ist Vorlauf 16 nicht erkennbar besser als Vorlauf 8. Gleichzeitig erreicht die größte Belegung der Plätze eines
Blocks bei 4 Plätzen und Vorlauf 4 und mehr in allen vorgerechneten Läufen 4 von 4 (alle Fahrzeugzahlen, beide Bauarten, ohne und mit Stillstände; Tabelle unten für einen Fall); mit 8 Plätzen steigt der Anteil an der Brückengrenze bis Vorlauf 16 weiter.
Ob die Plätze das Abflachen verursachen, ist nicht untersucht.

**Was sich am Block ändert** (Rahmen, 4 Fahrzeuge je Brücke, ohne Stillstände, 4 Plätze):

| Vorlauf h | Container lag schon am Block, als das Fahrzeug eintraf | Wartezeit des Fahrzeugs am Block | größte Belegung der Plätze eines Blocks (von 4, Mittel) |
|---|---|---|---|
| 0 | 2 % | 213 s | 1,0 |
| 1 | 35 % | 140 s | 2,3 |
| 2 | 57 % | 99 s | 3,2 |
| 4 | 74 % | 62 s | 4,0 |
| 8 | 82 % | 45 s | 4,0 |
| 16 | 81 % | 47 s | 4,0 |

**Spart Vorab Fahrzeuge?** Rahmen: ohne Vorab mit 6 Fahrzeugen je Brücke 28,9, mit 2 Fahrzeugen und Vorlauf 2 28,8. Straddle: ohne Vorab mit 6 Fahrzeugen je
Brücke 28,5, mit 2 Fahrzeugen und Vorlauf 1 28,5 (ohne Stillstände, 4 Plätze; Schwelle: mindestens 99 % des Werts mit 6 Fahrzeugen ohne Vorab; die Schwelle ist eine Setzung, verglichen sind nur die Flotten 2, 3, 4 und 6). Ohne Vorab genügen dafür schon 4 Fahrzeuge je Brücke beim Rahmen
und 3 beim Straddle (dort mit 99,1 % knapp über der Schwelle); gegen diese kleinste ausreichende Flotte spart Vorab in diesem Raster beim Rahmen 2 Fahrzeuge je Brücke, beim Straddle 1.

**Größeres Auftragsfenster statt Vorab?** Ein größeres Fenster bestellt Container früher und hält nach der Regel des Modells Fahrzeuge und Plätze früher belegt (nicht gemessen). Ohne Vorab, 4 Fahrzeuge
je Brücke, 4 Plätze, ohne Stillstände (Mittel der beendeten Läufe, in Klammern die verklemmten von 50):

| Bauart | Fenster 4 | Fenster 6 | Fenster 8 | ohne Fenster |
|---|---|---|---|---|
| Rahmen | 28,9 | 28,9 (17) | 28,9 (26) | 29,1 (32) |
| Straddle | 28,5 | – (50) | – (50) | – (50) |

Ein größeres Fenster bringt beim Rahmen kaum etwas (die Mittel beruhen nur auf den durchgekommenen Läufen; beim Straddle ist kein Lauf beendet) und verklemmt das Modell oft; mit Vorlauf 4 und Fenster 4 dagegen 34,3 und 34,1. Dagegen ist bei 4 und 8 Plätzen in keinem der 16 800 vorgerechneten
Läufe mit Fenster 4 ein Lauf verklemmt, auch nicht mit Vorlauf 16 und Reserve 0; bei 1 und 2 Plätzen schon (nach der Reserve).

**Kostet Reserve etwas?** Umschlag ohne Stillstände, 4 Fahrzeuge je Brücke, 4 Plätze, Reserve 0 / 1 / 2:

| Bauart | Vorlauf 4 | Vorlauf 8 |
|---|---|---|
| Rahmen | 34,3 / 34,1 / 32,9 | 35,4 / 34,3 / 32,7 |
| Straddle | 34,1 / 33,9 / 32,5 | 35,3 / 34,1 / 32,5 |

Reserve 2 kostet in allen 32 Einstellungen mit Vorlauf 4 oder 8 und 4 Plätzen Umschlag, im Mittel 6,9 %. Bei 4 und 8 Plätzen und Fenster 4 verklemmt kein Lauf ohne Reserve; bei 8 Plätzen kostet Reserve 2 kaum Umschlag (im Mittel 0,1 %).
Bei 1 oder 2 Plätzen verklemmen Läufe ohne Reserve; mit Reserve 1 oder 2 war in den vorgerechneten Läufen keiner verklemmt, und ist die Reserve mindestens so groß wie die Plätze, startet nach der Regel kein Vorab-Auftrag (nächster Abschnitt).

**Bei 2 und 1 Übergabeplatz je Block** (die Demo bietet beide an; dieselbe Messung, Reserve 0, Auftragsfenster 4). Zwei Zahlen: ohne / mit Stillständen. Ein Stern: In mindestens
einem der beiden Läufe ist ein Lauf verklemmt; der Gewinn gilt nur für die Zufalls-Seeds, in denen beide durchkamen, und zählt nie als deutlich.

2 Plätze:

| Bauart, Fahrzeuge je Brücke | ohne Vorab | h = 1 | h = 2 | h = 4 | h = 8 | h = 16 |
|---|---|---|---|---|---|---|
| Rahmen, 2 | 21,6 / 21,3 | +20,4 / +20,2 | +30,5 / +29,9 | +32,7 / +30,9 | +31,3 / +28,8 | +28,9 / +25,8 |
| Rahmen, 3 | 26,2 / 25,7 | +10,4 / +10,4 | +16,3 / +16,3 | +18,6 / +17,2 | +17,6 / +15,5 | +16,4 / +14,2 |
| Rahmen, 4 | 28,9 / 28,4 | +6,8 / +6,6 | +11,0 / +10,3 | +12,8 / +11,4 | +12,0 / +9,8 | +11,1 / +8,7 |
| Rahmen, 6 | 28,9 / 28,4 | +6,8 / +6,7 | +11,1 / +10,3 | +12,6 / +11,3 | +12,1 / +9,6 | +11,1 / +9,1 |
| Straddle, 2 | 23,0 / 22,9 | +24,1 / +23,2 | +34,6 / +32,5 | +37,5 / +35,3 | +36,7 / +33,2* | +34,0 / +30,6* |
| Straddle, 3 | 28,2 / 27,8 | +8,0 / +7,8 | +12,5 / +12,2 | +14,7 / +13,2 | +13,8 / +11,7 | +12,8 / +10,3 |
| Straddle, 4 | 28,5 / 28,0 | +7,2 / +7,0 | +11,8 / +11,2 | +13,4 / +12,2 | +12,5 / +10,7 | +11,8 / +9,5 |
| Straddle, 6 | 28,5 / 28,0 | +7,1 / +7,0 | +11,8 / +11,1 | +13,3 / +12,2 | +12,5 / +10,9 | +11,7 / +9,3 |

1 Platz:

| Bauart, Fahrzeuge je Brücke | ohne Vorab | h = 1 | h = 2 | h = 4 | h = 8 | h = 16 |
|---|---|---|---|---|---|---|
| Rahmen, 2 | 20,4 / 20,2 | +9,0 / +6,8 | +7,1 / +5,1 | +5,4 / +3,0 | +3,4 / +1,5 | +0,2 / −1,8 |
| Rahmen, 3 | 24,3 / 23,9 | +4,4 / +3,6 | +2,9 / +2,2 | +1,8 / +0,5 | +0,4 / −0,7 | −2,1 / −3,4 |
| Rahmen, 4 | 26,7 / 26,3 | +2,4 / +2,0 | +2,4 / +0,4 | +1,0 / −0,7 | ±0,0 / −1,7 | −1,9 / −3,4 |
| Rahmen, 6 | 26,7 / 26,3 | +2,4 / +2,1 | +2,2 / +0,6 | +1,1 / −0,6 | ±0,0 / −1,5 | −1,5 / −3,0 |
| Straddle, 2 | 21,8 / 21,8 | +13,0* / +11,7* | +12,2 / +10,4* | +9,6* / +8,0* | +7,2* / +4,7* | +3,5* / +2,5* |
| Straddle, 3 | 26,2 / 25,7 | +3,2 / +2,7 | +2,7 / +1,8 | +1,7 / +0,2 | +0,4 / −0,9 | −1,8 / −3,0 |
| Straddle, 4 | 26,3 / 26,0 | +3,1 / +1,9 | +2,2 / +0,8 | +1,2 / −0,9 | +0,4 / −1,6 | −1,5 / −3,3 |
| Straddle, 6 | 26,3 / 26,0 | +3,2 / +2,0 | +1,8 / +0,4 | +1,2 / −0,9 | +0,3 / −1,8 | −1,3 / −3,5 |

* **Bei 2 Plätzen** ist Vorlauf 4 in allen 16 Einstellungen (2 Bauarten × 4 Fahrzeugzahlen × ohne/mit Stillständen) der beste Vorlauf aus 1, 2, 4, 8 und 16 und deutlich besser als ohne Vorab: im Mittel +18,7 %,
  am wenigsten +11,3 %, am meisten +37,5 % (bester Vorlauf je Einstellung, auf denselben Zufalls-Seeds gewählt).
* **Bei 1 Platz** ist der Gewinn klein: bester Vorlauf ist 1 (in 15 von 16 Einstellungen) oder 2 (in 1), im Mittel +4,6 %, am wenigsten +1,9 %, am meisten +13,0 %; deutlich besser ist er in 12 von 16
  (zwei Einstellungen liegen unter 2 %, zwei haben verklemmte Läufe). Vorlauf 16 liegt in 13 von 16 Einstellungen unter dem Umschlag ohne Vorab, in 7 davon deutlich. Nach der Regel des Modells hält
  ein vorab ausgelagerter Container den einzigen Platz, bis sein Fahrzeug da ist; wie stark das wirkt, ist nicht gemessen.
* **Verklemmte Läufe** gibt es mit Auftragsfenster 4 in den vorgerechneten Läufen nur beim Straddle mit 2 Fahrzeugen je Brücke, Reserve 0 und Vorlauf 1 bis 16: bei 1 Platz in 86 von 500 Läufen, bei 2 Plätzen in 9 von 500. Ohne Vorab,
  beim Rahmen, beim ATT ohne Rahmen und beim Straddle mit 3, 4 oder 6 Fahrzeugen ist mit Fenster 4 kein Lauf verklemmt, ebenso in keinem Lauf mit Reserve 1 oder 2 (12 800 vorgerechnete Läufe mit Vorlauf 4 und 8). Bei größerem Fenster ohne Vorab verklemmen auch Rahmen und Straddle mit mehr Fahrzeugen (siehe „Größeres Auftragsfenster statt Vorab?“).
* **Reserve schützt hier, indem sie Vorab abschwächt:** Ist die Reserve mindestens so groß wie die Zahl der Plätze (1 und 2 bei 1 Platz, 2 bei 2 Plätzen), startet nach der Regel kein Vorab-Auftrag; der Umschlag liegt dann
  in allen 96 Einstellungen mit Vorlauf 4 oder 8 zwischen −0,4 % und +1,1 % des Umschlags ohne Vorab. Bei 2 Plätzen und Reserve 1 bleibt Vorab deutlich besser als ohne (in allen 32 Einstellungen mit Vorlauf 4 oder 8,
  zwischen +6,0 % und +23,4 %).

## Zahl → Test

| Aussage | Test in `tests/test_claims.py` |
|---|---|
| Tabelle Umschlag und Gewinn | `test_tabelle_gewinn`, `test_in_allen_einstellungen_deutlich` |
| Gewinn größer bei wenig Fahrzeugen | `test_viel_fahrzeuge_wenig_gewinn` |
| Bauarten ohne Vorab | `test_bauarten_ohne_vorab`, `test_bauarten_ohne_vorab_abweichung_bei_wenig_fahrzeugen` |
| Anteil an der Brückengrenze, Vorlauf 16 gegen 8, Belegung der Plätze | `test_anteil_an_der_brueckengrenze`, `test_vorlauf_16_bringt_nicht_mehr_als_8`, `test_belegung_bei_vier_plaetzen_in_allen_laeufen` |
| Was sich am Block ändert | `test_am_block` |
| Fahrzeuge sparen | `test_fahrzeuge_sparen`, `test_fahrzeuge_sparen_eingeschraenkt` |
| Auftragsfenster | `test_fenster`, `test_kein_lauf_mit_fenster_4_verklemmt`, `test_groessere_fenster_verklemmen_auch_rahmen_und_mehr_fahrzeuge` |
| Reserve, Verklemmung bei 1 Platz | `test_reserve`, `test_verklemmung_bei_einem_platz`, `test_reserve_ohne_verklemmung_in_den_vorgerechneten_laeufen` |
| Bei 1 und 2 Plätzen: Tabellen, Gewinn, verklemmte Läufe, Reserve | `test_wenig_plaetze_tabellen`, `test_wenig_plaetze_befunde`, `test_wenig_plaetze_verklemmung_und_reserve` |
| Texte der Schnellstart-Knöpfe | `test_preset_hilfen` |
| Eingeschränkte Sätze in README und App | `test_eingeschraenkte_texte_in_readme_und_app` |

Die Tests lesen die vorgerechneten Werte (`precomputed.json`); `tests/test_precomputed.py` rechnet eine Auswahl davon neu und vergleicht.

## Ehrliche Grenzen

| Was das Modell annimmt oder weglässt | Was daraus folgt |
|---|---|
| Keine Betriebsdaten: Zeiten, Wege und Häufigkeiten sind angenommen | Keine Aussage darüber, was ein bestimmtes Terminal leistet. Eine Quelle zur Wirkung des Vorab-Auslagerns habe ich nicht gefunden |
| Der Ausgangspunkt ist einfach: Ohne Vorab beginnt der Kran erst mit der Zuteilung des Fahrzeugs | Wie weit reale Terminals dem Kran schon Aufträge im Voraus geben, ist hier nicht untersucht. Der Gewinn hier ist der Wert einer Vorausschau gegenüber diesem einfachen Ausgangspunkt, nicht gegenüber der heutigen Praxis |
| Die Ladefolge ist bekannt und fest (Stauplan, der nie umgeworfen wird) | Ändert sich die Folge, sind vorab ausgelagerte Container im Weg; das ist nicht untersucht |
| Nur Laden, nur Rahmen und Straddle | Für das ATT ohne Rahmen und für das Löschen ist nichts untersucht |
| Eine kleine Anlage: 3 Brücken, 6 Blöcke, ein Stapelkran je Block | Ob der Gewinn in größeren Anlagen größer oder kleiner ist, ist nicht untersucht |
| Regeln fest: Fahrzeuge nach Zählen, Stapelkran nimmt den am längsten wartenden Auftrag, Aufträge mit Fahrzeug gehen vor | Andere Regeln, auch die aus dem zweiten Stück, sind mit Vorab nicht untersucht |
| Kein Verkehr, keine Navigation | Nur ein pauschaler Zeitfaktor |
| Der Befund „keine Verklemmung“ gilt für 4 und 8 Plätze, Fenster 4 und die gerechneten Läufe; bei 1 oder 2 Plätzen verklemmt ohne Reserve der Straddle mit 2 Fahrzeugen je Brücke (in den vorgerechneten Läufen, und in einer Suche, die nur mit 2 und 6 Fahrzeugen suchte) | Er ist nicht bewiesen; eine andere Kranregel oder eine andere Anlage könnte das ändern. Für 3 und 4 Fahrzeuge bei 1 oder 2 Plätzen zeigen die vorgerechneten Läufe keine Verklemmung, mehr nicht |
| Keine Landseite, kein anderer Kranauftrag: Der Kran hat beim Laden nur diese Aufträge | Die Zeit, die Vorab nutzt, ist im Modell sonst leer; mit anderer Kranarbeit kann der Gewinn kleiner ausfallen |

## Verifikation

* **Gleich dem Kern bei h = 0:** Mit Vorlauf 0 entstehen dieselben Protokollsätze wie im Kern (`tests/test_auswertung.py`, `tests/test_kern_vorab.py`).
* **Protokollprüfer** (`tk_pruefer.py`): liest nur das Ablaufprotokoll; ohne Befund in den geprüften Läufen (beide Bauarten, Vorlauf 0, 1, 2, 4, 8 und 16; ein Zufalls-Seed, 3 Fahrzeuge je Brücke, 4 Plätze, mit Stillständen, 220 Container;
  `tests/test_protokoll_und_draufsicht.py`).
* **Orakel** (`tests/test_oracle_kai_vorab.py`): Fahrzeiten; ein Handfall (eine Brücke, ein Fahrzeug) für die Zeitpunkte mit und ohne Vorab; die Vorab-Regeln
  (Vorlauf, Vorrang, Reserve, Belegung, jeder Container einmal aus- und einmal aufgenommen) am Protokoll; die Kennzahlen auf einem zweiten Rechenweg.
* **Zweite Umsetzung:** Vor der Übernahme wurde der Baustein mit einer zweiten, nur nach der Beschreibung gebauten Umsetzung verglichen (600 Läufe mit
  zufälligen Anlagen und 3 Randfälle, Vorlauf 0 bis 16, Reserve 0 bis 3, darunter 106 verklemmte; Zuteilungen, Kranstarts, Fertigzeiten, Einlagerungen, Ende und Verklemmung
  ohne Abweichung). Diese Umsetzung liegt nicht in diesem Repo. Beide sind KI-gestützt entstanden; Übereinstimmung heißt, dass der Code tut, was die
  Beschreibung sagt, nicht dass die Beschreibung einen Betrieb trifft.
* **Messung vorab und Bestätigung:** Fünf Aussagen wurden vor dem Vorrechnen festgelegt und zuerst auf den Zufalls-Seeds 5000 bis 5029 geprüft. Zwei traten ein: Vorab hilft
  (deutlich besser in mindestens 6 von 32 Einstellungen) und spart Fahrzeuge (mit weniger als 6 Fahrzeugen je Brücke mindestens 99 % des Werts ohne Vorab mit 6). Auf den hier
  benutzten Zufalls-Seeds 8000 bis 8049 gelten beide mit denselben Schwellen: Der beste Vorlauf aus 1, 2 und 4 ist in 32 von 32 Einstellungen deutlich besser, mit
  Reserve 1 wie mit Reserve 0, und das Sparen von Fahrzeugen trifft in allen vier Gruppen aus Bauart und Platzzahl zu. Die drei anderen traten in der
  Vormessung nicht ein: der größte Gewinn bei vielen Fahrzeugen (hier das Gegenteil), Verklemmung ohne Reserve im Bereich von 4 und 8 Plätzen und ein
  Gewinn von Vorlauf 4 über Vorlauf 2 hinaus von weniger als 1 % (er ist größer). Diese Messungen liegen nicht in diesem Repo und werden von den Tests nicht wiederholt.
* **Verklemmungssuche** (11 200 Läufe, Zufalls-Seeds 9000 bis 9099, Reserve 0, Vorlauf 0 bis 32, 1 und 2 Plätze je Block, 2 und 6 Fahrzeuge je Brücke, beide
  Bauarten, mit und ohne Stillstände; liegt nicht in diesem Repo): Verklemmungen gibt es, aber nur beim Straddle Carrier mit 2 Fahrzeugen je Brücke und nur bei 1 oder
  2 Plätzen, bei 1 Platz ab Vorlauf 2 (mit Vorlauf 32 in 46 von 100 Läufen ohne und 72 von 100 mit Stillständen), bei 2 Plätzen mit Stillständen ab Vorlauf 4 und
  ohne Stillstände ab Vorlauf 16. Weder der Rahmen noch 6 Fahrzeuge je Brücke noch Vorlauf 0 verklemmten. Mit Reserve 1 oder 2 war bei Vorlauf 4, 8, 16 und 32 in denselben Läufen keiner
  verklemmt (nur dort nachgerechnet); für 3 und 4 Fahrzeuge je Brücke liegt keine Messung vor. Ein Beispiel, das `tests/test_claims.py` nachrechnet: Straddle, 2 Fahrzeuge je Brücke, 1 Platz, Vorlauf 4, Zufalls-Seed 9031. Die Demo bietet 1, 2, 4 und 8 Plätze an; die vorgerechneten Läufe
  (50 Zufalls-Seeds 8000 bis 8049) bestätigen den Befund bei 1 und 2 Plätzen für Reserve 0 und Reserve 1 oder 2 (siehe „Bei 2 und 1 Übergabeplatz“), bei 4 und 8 Plätzen ist keiner verklemmt.
* **Oberfläche:** AppTest (Knöpfe, Auswahlen, Adresszeile), Presets, Layout, Urteils-Texte als reine Funktionen; das Zeichenskript der Draufsicht mit Node
  (ohne Node übersprungen).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `vab_constants.py` | Regler, Raster, Presets, Farben |
| `vab_evaluation.py` | Einzellauf, Kennzahlen, Vergleiche, Urteils-Texte |
| `vab_visualization.py` | Plotly-Abbildungen |
| `vab_presets.py` | Permalink, Schnellstart, Zufalls-Seed |
| `vab_pdf_export.py`, `vab_layout.py` | PDF-Bericht, fester Kopf |
| `ts_vorab.py` | Der Baustein: Vorab-Auslagern als Unterklasse des Terminals |
| `ts_takt.py`, `ts_sim.py` | Ereignisschleife (SimPy) und Abläufe |
| `tk_zufall.py`, `tk_anlage.py`, `tk_regeln.py` | Zufall, Anlage und Containerdaten, Schnittstelle der Regeln |
| `tk_protokoll.py`, `tk_masse.py`, `tk_pruefer.py` | Ablaufprotokoll, Maße, Prüfer |
| `tk_szene.py`, `tk_draufsicht.html` | Draufsicht: Protokoll → Zeitleisten, Zeichnen im Browser |
| `modul_frisch.py` | Neu laden nach einem Update |
| `precomputed.json`, `generate_precomputed.py` | Vorgerechnete Läufe (720 Einstellungen × 50 Zufalls-Seeds) |
| `tools/kern_abgleich.py` | Kopie des Kerns mit der Quelle vergleichen (nur dort, wo die Quelle liegt) |
| `tests/` | siehe Verifikation |

Die `tk_`- und `ts_`-Dateien und die `test_kern_*`-Tests sind unveränderte Kopien aus der gemeinsamen Quelle der Reihe (`tests/test_kern_kopie.py`).

## Bewusst nicht umgesetzt

Löschen, ATT ohne Rahmen mit Vorab, wechselnde Ladefolge, andere Kranregeln, größere Anlagen, Verkehr und Kollisionen.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Die Werte neu vorrechnen (36 000 Läufe; die Dauer hängt stark von Rechner und Auslastung ab und ist hier nicht angegeben): `python generate_precomputed.py 8`.

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, SimPy, NumPy, Plotly und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
