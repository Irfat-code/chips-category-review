"""Chips category dashboard (Dash + Plotly).

Run from the project root:
    pip install -r requirements.txt
    python dashboard/app.py
then open http://127.0.0.1:8050 in a browser.

All numbers come from src/chips.py, the same code the notebook uses.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import chips  # noqa: E402

# --------------------------------------------------------------------------- #
# Data (cleaned once at start-up)
# --------------------------------------------------------------------------- #
DF, _ = chips.clean(chips.load_raw())
FULL_YEAR = chips.full_year_stores(DF)
_store = chips.store_table(DF[DF["STORE_NBR"].isin(FULL_YEAR)])
STORE_GROUP = pd.Series(np.where(_store["sales"] >= 6000, "High-sales stores", "Low-sales stores"),
                        index=_store.index)
DF["STORE_GROUP"] = DF["STORE_NBR"].map(STORE_GROUP).fillna("Part-year stores")
SEGMENT = chips.rfm_segments(chips.customer_table(DF))["segment"]  # segments use the full year
DF["SEGMENT"] = DF["LYLTY_CARD_NBR"].map(SEGMENT)

BRANDS = chips.brand_table(DF).index.tolist()
PACK_BANDS = [str(b) for b in DF["PACK_BAND"].cat.categories]
GROUPS = ["High-sales stores", "Low-sales stores", "Part-year stores"]
FIRST_DAY, LAST_DAY = (DF["DATE"].min().strftime("%Y-%m-%d"), DF["DATE"].max().strftime("%Y-%m-%d"))

# --------------------------------------------------------------------------- #
# Style
# --------------------------------------------------------------------------- #
ACCENT, ACCENT_DARK, WARM, GREY = "#257de0", "#1a5aa6", "#f47230", "#9a9a9a"
INK, INK_2, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#f7f7f5"
FONT = "Inter, 'Segoe UI', Arial, sans-serif"


def base_layout(fig: go.Figure, title: str, height: int = 340) -> go.Figure:
    fig.update_layout(
        title={"text": title, "x": 0, "xanchor": "left", "font": {"size": 15, "color": INK}},
        height=height, margin={"l": 10, "r": 20, "t": 50, "b": 10},
        paper_bgcolor="white", plot_bgcolor="white", font={"family": FONT, "color": INK_2, "size": 12},
        showlegend=False, hoverlabel={"bgcolor": "white", "font": {"family": FONT}},
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=GRID)
    return fig


def empty_figure(title: str) -> go.Figure:
    fig = base_layout(go.Figure(), title)
    fig.add_annotation(text="No sales match these filters", showarrow=False, font={"size": 14, "color": INK_2})
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig


# --------------------------------------------------------------------------- #
# Figures
# --------------------------------------------------------------------------- #
def fig_daily(d: pd.DataFrame) -> go.Figure:
    title = "Daily sales: flat except Christmas and the two single-pack weeks"
    if d.empty:
        return empty_figure(title)
    s = d.groupby("DATE")["TOT_SALES"].sum()
    roll = s.rolling(7, center=True, min_periods=4).mean()
    fig = go.Figure()
    for a, b in chips.SINGLE_PACK_WEEKS:
        fig.add_vrect(x0=pd.Timestamp(a) - pd.Timedelta(hours=12), x1=pd.Timestamp(b) + pd.Timedelta(hours=12),
                      fillcolor=WARM, opacity=0.15, line_width=0)
    fig.add_trace(go.Scatter(x=s.index, y=s.values, mode="lines", line={"color": ACCENT, "width": 1},
                             opacity=0.35, name="Daily", hovertemplate="%{x|%a %d %b %Y}<br>$%{y:,.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=roll.index, y=roll.values, mode="lines", line={"color": ACCENT_DARK, "width": 2.5},
                             name="7-day average", hovertemplate="7-day avg: $%{y:,.0f}<extra></extra>"))
    fig = base_layout(fig, title)
    fig.update_layout(hovermode="x unified")
    fig.update_yaxes(tickprefix="$", tickformat=",.0f", title=None)
    return fig


def fig_basket(d: pd.DataFrame) -> go.Figure:
    title = "Packs bought per purchase"
    if d.empty:
        return empty_figure(title)
    q = d["PROD_QTY"].clip(upper=5).value_counts(normalize=True).sort_index() * 100
    labels = [str(i) if i < 5 else "5+" for i in q.index]
    colors = [ACCENT if i == 2 else GREY for i in q.index]
    fig = go.Figure(go.Bar(x=labels, y=q.values, marker_color=colors, text=[f"{v:.0f}%" for v in q.values],
                           textposition="outside", hovertemplate="%{x} packs: %{y:.1f}% of purchases<extra></extra>"))
    fig = base_layout(fig, title)
    fig.update_yaxes(range=[0, 105], ticksuffix="%")
    return fig


def fig_segments(d: pd.DataFrame) -> go.Figure:
    title = "Sales by customer segment"
    if d.empty:
        return empty_figure(title)
    s = d.groupby("SEGMENT")["TOT_SALES"].sum().reindex(chips.SEGMENT_ORDER).fillna(0)
    share = s / s.sum() * 100
    fig = go.Figure(go.Bar(x=share.values[::-1], y=share.index[::-1], orientation="h", marker_color=ACCENT,
                           text=[f"{v:.0f}%" for v in share.values[::-1]], textposition="outside",
                           hovertemplate="%{y}: %{x:.1f}% of sales<extra></extra>"))
    fig = base_layout(fig, title)
    fig.update_xaxes(range=[0, max(share.max() * 1.2, 1)], visible=False)
    return fig


def fig_brands(d: pd.DataFrame) -> go.Figure:
    title = "Top brands by sales"
    if d.empty:
        return empty_figure(title)
    b = d.groupby("BRAND")["TOT_SALES"].sum().sort_values(ascending=False).head(10)[::-1]
    share = b / d["TOT_SALES"].sum() * 100
    fig = go.Figure(go.Bar(x=share.values, y=share.index, orientation="h", marker_color=ACCENT,
                           text=[f"{v:.1f}%" for v in share.values], textposition="outside",
                           customdata=b.values,
                           hovertemplate="%{y}: %{x:.1f}% of sales ($%{customdata:,.0f})<extra></extra>"))
    fig = base_layout(fig, title)
    fig.update_xaxes(range=[0, max(share.max() * 1.25, 1)], visible=False)
    return fig


def fig_packs(d: pd.DataFrame) -> go.Figure:
    title = "Sales by pack size"
    if d.empty:
        return empty_figure(title)
    p = d.groupby("PACK_BAND", observed=False)["TOT_SALES"].sum()
    share = p / p.sum() * 100
    colors = [ACCENT if "Medium" in str(i) else GREY for i in share.index]
    fig = go.Figure(go.Bar(x=[str(i) for i in share.index], y=share.values, marker_color=colors,
                           text=[f"{v:.0f}%" for v in share.values], textposition="outside",
                           hovertemplate="%{x}: %{y:.1f}% of sales<extra></extra>"))
    fig = base_layout(fig, title)
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    return fig


def fig_stores(d: pd.DataFrame) -> go.Figure:
    title = "Full-year stores by annual sales"
    st = chips.store_table(d[d["STORE_NBR"].isin(FULL_YEAR)]) if not d.empty else pd.DataFrame()
    if st.empty:
        return empty_figure(title)
    st["group"] = STORE_GROUP.reindex(st.index)
    fig = go.Figure()
    for g, color in (("Low-sales stores", GREY), ("High-sales stores", ACCENT)):
        x = st.loc[st["group"] == g, "sales"]
        fig.add_trace(go.Histogram(x=x, name=g, marker_color=color, xbins={"size": 500},
                                   hovertemplate=f"{g}<br>$%{{x}}: %{{y}} stores<extra></extra>"))
    fig = base_layout(fig, title)
    fig.update_layout(barmode="overlay", showlegend=True,
                      legend={"orientation": "h", "y": 1.02, "x": 1, "xanchor": "right", "yanchor": "bottom"})
    fig.update_xaxes(tickprefix="$", tickformat=",.0f", title="Annual chip sales per store")
    fig.update_yaxes(title="Stores")
    return fig


# --------------------------------------------------------------------------- #
# Layout
# --------------------------------------------------------------------------- #
def kpi_card(label: str, value_id: str, note: str = "") -> html.Div:
    return html.Div(className="kpi", children=[
        html.Div(label, className="kpi-label"),
        html.Div(id=value_id, className="kpi-value"),
        html.Div(note, className="kpi-note"),
    ])


def card(graph_id: str, note: str) -> html.Div:
    return html.Div(className="card", children=[
        dcc.Graph(id=graph_id, config={"displayModeBar": False}),
        html.P(note, className="card-note"),
    ])


app = Dash(__name__, title="Chips Category Review")
server = app.server

app.layout = html.Div(className="page", children=[
    html.Header(className="header", children=[
        html.H1("Chips Category Review"),
        html.P("One year of chip sales (Jul 2018 – Jun 2019), cleaned: 249,667 purchases, 71,517 loyalty "
               "cardholders, 271 stores. Filters apply to every chart."),
    ]),
    html.Div(className="filters", children=[
        html.Div([html.Label("Dates"), dcc.DatePickerRange(
            id="dates", min_date_allowed=FIRST_DAY, max_date_allowed=LAST_DAY,
            start_date=FIRST_DAY, end_date=LAST_DAY, display_format="D MMM YYYY")]),
        html.Div([html.Label("Store group"), dcc.Dropdown(
            id="groups", options=GROUPS, value=GROUPS, multi=True, clearable=False)]),
        html.Div([html.Label("Brand"), dcc.Dropdown(
            id="brands", options=BRANDS, value=[], multi=True, placeholder="All brands")]),
        html.Div([html.Label("Pack size"), dcc.Dropdown(
            id="packs", options=PACK_BANDS, value=[], multi=True, placeholder="All pack sizes")]),
    ]),
    html.Div(className="kpis", children=[
        kpi_card("Sales", "kpi-sales"),
        kpi_card("Purchases", "kpi-txns"),
        kpi_card("Customers", "kpi-customers", "loyalty cards"),
        kpi_card("Spend per purchase", "kpi-spend"),
        kpi_card("Single-pack purchases", "kpi-single", "a typical day: 8%"),
    ]),
    html.Div(className="grid wide", children=[
        card("chart-daily", "Shaded: 14–20 Aug 2018 and 14–20 May 2019, when two-thirds of purchases were single packs "
                      "and sales fell 19% with the same number of shoppers."),
    ]),
    html.Div(className="grid", children=[
        card("chart-basket", "Nine in ten purchases are exactly 2 packs, whatever the price."),
        card("chart-stores", "Similar customer numbers; high-sales stores win on repeat visits (5.1 vs 1.6 a year)."),
    ]),
    html.Div(className="grid three", children=[
        card("chart-segments", "Segments from recency and frequency of purchase over the full year."),
        card("chart-brands", "Kettle leads at a 34% price premium per 100g."),
        card("chart-packs", "Mid-size packs (150–200g) carry the category."),
    ]),
    html.Footer("By Anna Tafri · Data: Quantium virtual experience · Analysis notebook in the same repository"),
])


@app.callback(
    [Output("kpi-sales", "children"), Output("kpi-txns", "children"), Output("kpi-customers", "children"),
     Output("kpi-spend", "children"), Output("kpi-single", "children"),
     Output("chart-daily", "figure"), Output("chart-basket", "figure"), Output("chart-stores", "figure"),
     Output("chart-segments", "figure"), Output("chart-brands", "figure"), Output("chart-packs", "figure")],
    [Input("dates", "start_date"), Input("dates", "end_date"), Input("groups", "value"),
     Input("brands", "value"), Input("packs", "value")],
)
def update(start, end, groups, brands, packs):
    d = filter_data(start, end, groups, brands, packs)
    if d.empty:
        kpi = ["–"] * 5
    else:
        k = chips.kpis(d)
        kpi = [f"${k['sales']:,.0f}", f"{k['transactions']:,}", f"{k['customers']:,}",
               f"${k['spend_per_txn']:.2f}", f"{(d['PROD_QTY'] == 1).mean():.0%}"]
    return (*kpi, fig_daily(d), fig_basket(d), fig_stores(d), fig_segments(d), fig_brands(d), fig_packs(d))


def filter_data(start, end, groups, brands, packs) -> pd.DataFrame:
    d = DF
    if start:
        d = d[d["DATE"] >= pd.Timestamp(start)]
    if end:
        d = d[d["DATE"] <= pd.Timestamp(end)]
    d = d[d["STORE_GROUP"].isin(groups or [])]
    if brands:
        d = d[d["BRAND"].isin(brands)]
    if packs:
        d = d[d["PACK_BAND"].astype(str).isin(packs)]
    return d


if __name__ == "__main__":
    app.run(debug=False)
