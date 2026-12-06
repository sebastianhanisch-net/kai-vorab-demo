"""Plotly-Abbildungen. Alle Achsen sind gesperrt, damit Touch-Scrollen nicht am Diagramm hängen bleibt."""

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import vab_constants as C


def _fest(fig, hoehe, x_titel=None, y_titel=None):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    if x_titel is not None:
        fig.update_xaxes(title=x_titel)
    if y_titel is not None:
        fig.update_yaxes(title=y_titel)
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", yanchor="bottom", y=1.06, x=0),
                      separators=", ")
    return fig


def _ausgeduennt(zeiten, punkte=200):
    schritt = max(1, len(zeiten) // punkte)
    auswahl = list(range(0, len(zeiten), schritt))
    if auswahl and auswahl[-1] != len(zeiten) - 1:
        auswahl.append(len(zeiten) - 1)
    return [zeiten[i] / 3_600_000 for i in auswahl], [i + 1 for i in auswahl]


def fortschritt(reihen: list):
    """Fertige Container je Brücke über der Zeit, ein Feld je Lauf. `reihen`: (Titel, Farbe, Fertigzeiten je Brücke in ms)."""
    fig = make_subplots(rows=len(reihen), cols=1, shared_xaxes=True, vertical_spacing=0.12, subplot_titles=[t for t, _, _ in reihen])
    for zeile, (_, farbe, je_bruecke) in enumerate(reihen, 1):
        for b, zeiten in enumerate(je_bruecke):
            if not zeiten:
                continue
            x, y = _ausgeduennt(zeiten)
            fig.add_trace(go.Scatter(x=x, y=y, mode="lines", name="Brücke %d" % (b + 1), legendgroup=str(b), showlegend=zeile == 1,
                                     line=dict(color=farbe, dash=("solid", "dash", "dot")[b], width=2),
                                     hovertemplate="%{y} Container nach %{x:.1f} h<extra>Brücke " + str(b + 1) + "</extra>"), row=zeile, col=1)
        fig.update_yaxes(title="fertige Container", row=zeile, col=1)
    fig.update_xaxes(title="Stunden seit Beginn", row=len(reihen), col=1)
    return _fest(fig, 240 * len(reihen) + 60)


def umschlag_ueber_vorlauf(je: dict, grenze: float | None):
    """Umschlag über dem Vorlauf, eine Linie je Fahrzeugzahl, ein Feld je Bauart. `je`: Bauart → {Fahrzeuge: {Vorlauf: Mittel}}; None (kein Lauf beendet) bleibt eine Lücke in der Linie."""
    fig = make_subplots(rows=1, cols=len(je), subplot_titles=[C.BAUART_NAME[b] for b in je], shared_yaxes=True)
    for spalte, (bauart, flotten) in enumerate(je.items(), 1):
        for f, reihe in flotten.items():
            fig.add_trace(go.Scatter(x=["%d" % h for h in reihe], y=list(reihe.values()), mode="lines+markers", name="%d Fahrzeuge je Brücke" % f,
                                     legendgroup=str(f), showlegend=spalte == 1, line=dict(color=C.FLOTTE_FARBE[f], width=2),
                                     hovertemplate="Vorlauf %{x}: %{y:.1f}<extra>" + "%d Fahrzeuge" % f + "</extra>"), row=1, col=spalte)
        if grenze is not None:
            fig.add_shape(type="line", x0=0, x1=1, xref="x%s domain" % (spalte if spalte > 1 else ""), y0=grenze, y1=grenze,
                          yref="y%s" % (spalte if spalte > 1 else ""), line=dict(color=C.FARBE_GRENZE, width=1, dash="dash"))
            if spalte == 1:
                fig.add_annotation(text="Brückengrenze", x=1, xref="x domain", y=grenze, yref="y", yanchor="bottom", xanchor="right", showarrow=False,
                                   font=dict(color=C.FARBE_GRENZE, size=11))
        fig.update_xaxes(type="category", title="Vorlauf h", row=1, col=spalte)
    fig.update_yaxes(title="Container je Brückenstunde", row=1, col=1)
    werte = [w for flotten in je.values() for reihe in flotten.values() for w in reihe.values() if w is not None]
    if grenze is not None and werte:
        fig.update_yaxes(range=[min(werte) - 1, grenze * 1.03])
    return _fest(fig, 380)


def gewinn_ueber_vorlauf(je: dict):
    """Gewinn gegen ohne Vorab in Prozent. `je`: Bauart → {Fahrzeuge: {Vorlauf: Prozent}}."""
    fig = make_subplots(rows=1, cols=len(je), subplot_titles=[C.BAUART_NAME[b] for b in je], shared_yaxes=True)
    for spalte, (bauart, flotten) in enumerate(je.items(), 1):
        for f, reihe in flotten.items():
            fig.add_trace(go.Scatter(x=["%d" % h for h in reihe], y=list(reihe.values()), mode="lines+markers", name="%d Fahrzeuge je Brücke" % f,
                                     legendgroup=str(f), showlegend=spalte == 1, line=dict(color=C.FLOTTE_FARBE[f], width=2),
                                     hovertemplate="Vorlauf %{x}: %{y:+.1f} %<extra>" + "%d Fahrzeuge" % f + "</extra>"), row=1, col=spalte)
        fig.update_xaxes(type="category", title="Vorlauf h", row=1, col=spalte)
    fig.update_yaxes(title="Gewinn gegen ohne Vorab (%)", row=1, col=1)
    return _fest(fig, 360)
