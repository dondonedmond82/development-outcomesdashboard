"""Plotly Dash dashboard.

Run from the project folder:
    python app/main.py
then open http://127.0.0.1:8050
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dash import Dash, Input, Output, dash_table, dcc, html  # noqa: E402

from app import charts  # noqa: E402

DATA = charts.load_data()
OBS, PROGRESS, QUALITY = DATA["observations"], DATA["progress"], DATA["quality"]
INDICATORS, REGIONAL, REFRESH = DATA["indicators"], DATA["regional"], DATA["refresh_log"]
COUNTRIES = (OBS[["country_code", "country_name"]].drop_duplicates()
             .set_index("country_code")["country_name"].to_dict())
AREAS = INDICATORS[["area", "area_label"]].drop_duplicates()
QUALITY_SUMMARY = (DATA["quality_summary"]
                   .merge(INDICATORS[["code", "name"]], left_on="indicator_code", right_on="code")
                   .drop(columns="code"))
QUALITY_SUMMARY = QUALITY_SUMMARY[["name"] + [c for c in QUALITY_SUMMARY.columns if c != "name"]]
DEFAULT_COUNTRIES = [c for c in ["CAF", "CMR", "KEN", "SEN", "RWA"] if c in COUNTRIES]

CELL = {"fontFamily": '"Segoe UI", Roboto, Helvetica, Arial, sans-serif', "fontSize": 13,
        "padding": "6px", "textAlign": "left", "whiteSpace": "normal", "height": "auto"}

app = Dash(__name__, title="Development Outcomes Dashboard")
server = app.server  # for deployment with gunicorn


def kpi(label: str, value_id: str) -> html.Div:
    return html.Div([html.Div(label, className="kpi-label"), html.Div(id=value_id, className="kpi-value")],
                    className="kpi")


refresh = REFRESH.iloc[0]
app.layout = html.Div(className="page", children=[
    html.H1("Development Outcomes Indicator Dashboard"),
    html.P(f"Sub-Saharan Africa · {refresh['start_year']}–{refresh['end_year']} · "
           f"Source: {refresh['source']} · Last refresh: {refresh['refreshed_at']}",
           className="subtitle"),

    html.Div(className="filters", children=[
        html.Div([html.Label("Outcome area"),
                  dcc.Dropdown(id="area", options=[{"label": r.area_label, "value": r.area}
                                                   for r in AREAS.itertuples()],
                               value=AREAS["area"].iloc[0], clearable=False)]),
        html.Div([html.Label("Indicator"), dcc.Dropdown(id="indicator", clearable=False)]),
        html.Div([html.Label("Countries"),
                  dcc.Dropdown(id="countries", multi=True, value=DEFAULT_COUNTRIES,
                               options=[{"label": n, "value": c}
                                        for c, n in sorted(COUNTRIES.items(), key=lambda x: x[1])])]),
    ]),

    html.Div(className="kpis", children=[
        kpi("Countries on track or achieved", "kpi-on"),
        kpi("Countries off track", "kpi-off"),
        kpi("Insufficient data", "kpi-nodata"),
        kpi("Average data coverage", "kpi-coverage"),
    ]),

    dcc.Tabs([
        dcc.Tab(label="Trends and targets", children=[
            dcc.Graph(id="trend"),
            html.P("Dashed lines show each country's straight-line path from its baseline "
                   "to the target (star).", className="note"),
            dash_table.DataTable(id="progress-table", page_size=15, sort_action="native",
                                 filter_action="native", style_table={"overflowX": "auto"},
                                 style_cell=CELL,
                                 style_header={"fontWeight": "bold"},
                                 style_data_conditional=[
                                     {"if": {"filter_query": f'{{Status}} = "{s}"', "column_id": "Status"},
                                      "color": col, "fontWeight": "bold"}
                                     for s, col in charts.STATUS_COLORS.items()]),
        ]),
        dcc.Tab(label="Progress overview", children=[dcc.Graph(id="status")]),
        dcc.Tab(label="Data quality", children=[
            dcc.Graph(figure=charts.coverage_heatmap(QUALITY, INDICATORS, COUNTRIES)),
            dash_table.DataTable(
                data=QUALITY_SUMMARY.to_dict("records"),
                columns=[{"name": c.replace("_", " ").capitalize(), "id": c}
                         for c in QUALITY_SUMMARY.columns],
                page_size=12, sort_action="native",
                style_cell=CELL,
                style_header={"fontWeight": "bold"}),
        ]),
    ]),
])


@app.callback(Output("indicator", "options"), Output("indicator", "value"), Input("area", "value"))
def update_indicators(area):
    inds = INDICATORS[INDICATORS["area"] == area]
    return [{"label": r.name, "value": r.code} for r in inds.itertuples()], inds["code"].iloc[0]


@app.callback(
    Output("trend", "figure"), Output("progress-table", "data"),
    Output("progress-table", "columns"), Output("status", "figure"),
    Output("kpi-on", "children"), Output("kpi-off", "children"),
    Output("kpi-nodata", "children"), Output("kpi-coverage", "children"),
    Input("indicator", "value"), Input("countries", "value"), Input("area", "value"),
)
def update_views(indicator, countries, area):
    countries = countries or DEFAULT_COUNTRIES
    prog = PROGRESS[PROGRESS["indicator_code"] == indicator]
    counts = prog["status"].value_counts()
    coverage = QUALITY.loc[QUALITY["indicator_code"] == indicator, "coverage"].mean()
    table = charts.progress_table(PROGRESS, indicator)
    return (
        charts.trend_chart(OBS, REGIONAL, PROGRESS, indicator, countries),
        table.to_dict("records"),
        [{"name": c, "id": c} for c in table.columns],
        charts.status_chart(PROGRESS, area),
        str(counts.get("on track", 0) + counts.get("achieved", 0)),
        str(counts.get("off track", 0)),
        str(counts.get("insufficient data", 0)),
        f"{coverage:.0%}",
    )


if __name__ == "__main__":
    app.run(debug=os.environ.get("DASH_DEBUG") == "1",
            host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 8050)))
