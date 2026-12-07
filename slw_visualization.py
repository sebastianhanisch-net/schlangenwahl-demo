"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben.
Fehlerbalken sind ± ein Standardfehler des Mittels über die Läufe."""

import plotly.graph_objects as go

import slw_constants as C


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.25), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_waits(rows: list[dict]):
    """Balken der mittleren Wartezeit je Regel; rows: {label, mean, se, color}."""
    fig = go.Figure(go.Bar(
        x=[r["label"] for r in rows], y=[r["mean"] for r in rows], marker_color=[r["color"] for r in rows],
        error_y=dict(type="data", array=[r["se"] for r in rows], visible=True),
        hovertemplate="%{x}: %{y:.2f} s<extra></extra>"))
    fig.update_yaxes(title_text="Mittlere Wartezeit (s)", rangemode="tozero")
    return _base(fig)


def build_ratio_lines(rows: list[dict], title_rho: str = "Last"):
    """Verhältnis „nur Köpfe“ / gemeinsame Schlange über die Kassenzahl, eine Linie je Last; nur stabil messbare Zellen als Punkt."""
    fig = go.Figure()
    for rho in C.RHOS:
        sel = [r for r in rows if r["rho"] == rho and r["ratio_stable"]]
        if not sel:
            continue
        fig.add_trace(go.Scatter(
            x=[r["c"] for r in sel], y=[r["ratio"][0] for r in sel], mode="lines+markers", name=f"{title_rho} {round(100 * rho)} %",
            error_y=dict(type="data", array=[r["ratio"][1] for r in sel], visible=True),
            hovertemplate="c = %{x}: %{y:.2f}-fach<extra></extra>"))
    fig.update_xaxes(title_text="Kassen c", type="log", tickvals=list(C.LINIE_C), ticktext=[str(c) for c in C.LINIE_C])
    fig.update_yaxes(title_text="Wartezeit nur Köpfe ÷ gemeinsame Schlange", rangemode="tozero")
    return _base(fig)


def build_q_curve(points: list[dict], heads: tuple, pooled: tuple):
    """Mittlere Wartezeit beim Wechseln über den Anteil q aufmerksamer Kundschaft; waagerecht: „nur Köpfe“ (q = 0) und gemeinsame Schlange."""
    xs = [p["q"] for p in points]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=[p["mean"] for p in points], mode="lines+markers", name="Wechseln", line=dict(color=C.COLORS["jockey"], width=3),
                             error_y=dict(type="data", array=[p["se"] for p in points], visible=True), hovertemplate="q = %{x:.0%}: %{y:.2f} s<extra></extra>"))
    fig.add_trace(go.Scatter(x=[min(xs), max(xs)], y=[heads[0]] * 2, mode="lines", name="nur Köpfe", line=dict(color=C.COLORS["heads"], dash="dash")))
    fig.add_trace(go.Scatter(x=[min(xs), max(xs)], y=[pooled[0]] * 2, mode="lines", name="gemeinsame Schlange", line=dict(color=C.COLORS["pooled"], dash="dot")))
    fig.update_xaxes(title_text="Anteil aufmerksamer Kundschaft q", tickformat=".0%")
    fig.update_yaxes(title_text="Mittlere Wartezeit (s)", rangemode="tozero")
    return _base(fig)


def build_sigma_curve(ns: dict):
    """Restarbeit mit Schätzfehler: mittlere Wartezeit über σ; waagerecht: gemeinsame Schlange, nur Köpfe und (falls vorhanden) Artikelzahl."""
    sig = sorted(ns["sigma"], key=float)
    xs = [float(s) for s in sig]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=[ns["sigma"][s]["wait"][0] for s in sig], mode="lines+markers", name="Restarbeit mit Schätzfehler", line=dict(color=C.COLORS["sigma"], width=3),
                             error_y=dict(type="data", array=[ns["sigma"][s]["wait"][1] for s in sig], visible=True), hovertemplate="σ = %{x}: %{y:.2f} s<extra></extra>"))
    for key, name, color, dash in (("pooled", "gemeinsame Schlange", C.COLORS["pooled"], "dot"), ("heads", "nur Köpfe", C.COLORS["heads"], "dash"), ("items", "Artikelzahl", C.COLORS["items"], "dashdot")):
        if ns.get(key) is not None:
            fig.add_trace(go.Scatter(x=[min(xs), max(xs)], y=[ns[key][0]] * 2, mode="lines", name=name, line=dict(color=color, dash=dash)))
    fig.update_xaxes(title_text="Schätzfehler σ (Faktor exp(σ·Z) auf die wahre Restarbeit)", type="log", tickvals=xs, ticktext=[str(x).replace(".", ",") for x in xs])
    fig.update_yaxes(title_text="Mittlere Wartezeit (s)", rangemode="tozero")
    return _base(fig)


def build_express(rows: list[dict]):
    """Gruppierte Balken: mittlere Wartezeit aller, der Kleinen und der Großen je Konfiguration; rows: {label, all, small, large} mit (Mittel, se) oder None."""
    fig = go.Figure()
    for key, name, color in (("all", "alle", "#4c78a8"), ("small", "Kleine (bis zur Grenze)", "#6a9955"), ("large", "Große", "#c1503c")):
        vals = [r.get(key) for r in rows]
        fig.add_trace(go.Bar(x=[r["label"] for r in rows], y=[v[0] if v else None for v in vals], name=name, marker_color=color,
                             error_y=dict(type="data", array=[v[1] if v else 0 for v in vals], visible=True),
                             hovertemplate="%{x} (" + name + "): %{y:.1f} s<extra></extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Mittlere Wartezeit (s)", rangemode="tozero")
    return _base(fig, height=380)
