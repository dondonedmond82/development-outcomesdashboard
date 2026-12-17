"""Charts and data helpers shared by the Dash and Streamlit dashboards."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline import load  # noqa: E402
from pipeline.targets import STATUS_ORDER  # noqa: E402

STATUS_COLORS = {
    "achieved": "#1a7f4b",
    "on track": "#4caf7d",
    "off track": "#d9534f",
    "insufficient data": "#b0b7c3",
    "no target": "#e0e0e0",
}
FLAG_COLORS = {"ok": "#1a7f4b", "warning": "#e8a33d", "fail": "#d9534f"}


def load_data() -> dict[str, pd.DataFrame]:
    return load.read_all()


def trend_chart(obs: pd.DataFrame, regional: pd.DataFrame, progress: pd.DataFrame,
                indicator: str, countries: list[str]) -> go.Figure:
    """Lines for the chosen countries, the regional median, and each country's target path."""
    data = obs[(obs["indicator_code"] == indicator) & (obs["country_code"].isin(countries))]
    data = data.dropna(subset=["value"])
    name = obs.loc[obs["indicator_code"] == indicator, "indicator_name"].iloc[0]

    fig = px.line(data, x="year", y="value", color="country_name", markers=True,
                  labels={"value": name, "year": "Year", "country_name": "Country"})

    reg = regional[regional["indicator_code"] == indicator]
    fig.add_scatter(x=reg["year"], y=reg["median_value"], mode="lines",
                    name="Sub-Saharan Africa (median)",
                    line=dict(color="#555", dash="dot", width=2))

    colors = {t.name: t.line.color for t in fig.data}
    prog = progress[(progress["indicator_code"] == indicator)
                    & (progress["country_code"].isin(countries))]
    for _, row in prog.dropna(subset=["baseline_value"]).iterrows():
        color = colors.get(row["country_name"], "#888")
        fig.add_scatter(
            x=[row["baseline_year"], row["target_year"]],
            y=[row["baseline_value"], row["target_value"]],
            mode="lines+markers", showlegend=False, opacity=0.45,
            line=dict(dash="dash", width=1, color=color),
            marker=dict(symbol=["circle", "star"], size=[6, 11]),
            hovertemplate=f"{row['country_name']} target path<br>%{{x}}: %{{y:.1f}}<extra></extra>",
        )

    fig.update_layout(margin=dict(l=10, r=10, t=30, b=10), legend_title_text="",
                      hovermode="x unified", template="plotly_white", height=450)
    return fig


def status_chart(progress: pd.DataFrame, area: str | None = None) -> go.Figure:
    """Stacked bars: how many countries are on or off track for each indicator."""
    df = progress if not area else progress[progress["area"] == area]
    counts = (df.groupby(["indicator_name", "status"]).size().reset_index(name="countries"))
    fig = px.bar(counts, y="indicator_name", x="countries", color="status", orientation="h",
                 category_orders={"status": STATUS_ORDER}, color_discrete_map=STATUS_COLORS,
                 labels={"indicator_name": "", "countries": "Number of countries", "status": ""})
    fig.update_layout(margin=dict(l=10, r=10, t=30, b=10), template="plotly_white",
                      height=180 + 45 * counts["indicator_name"].nunique(),
                      legend=dict(orientation="h", y=-0.45))
    return fig


def coverage_heatmap(quality: pd.DataFrame, indicators: pd.DataFrame,
                     countries: dict[str, str]) -> go.Figure:
    """Share of years with data, per country (rows) and indicator (columns)."""
    names = indicators.set_index("code")["name"].str.slice(0, 35)
    pivot = quality.pivot(index="country_code", columns="indicator_code", values="coverage")
    pivot.index = [countries.get(c, c) for c in pivot.index]
    pivot.columns = [names.get(c, c) for c in pivot.columns]
    fig = px.imshow(pivot.sort_index(ascending=False), color_continuous_scale="Greens",
                    zmin=0, zmax=1, aspect="auto", labels=dict(color="Coverage"))
    fig.update_layout(margin=dict(l=10, r=10, t=30, b=10), height=900,
                      xaxis_tickangle=-35)
    return fig


def progress_table(progress: pd.DataFrame, indicator: str) -> pd.DataFrame:
    cols = {
        "country_name": "Country", "baseline_year": "Baseline year",
        "baseline_value": "Baseline", "latest_year": "Latest year", "latest_value": "Latest",
        "expected_value": "Expected now", "target_value": "Target", "target_year": "Target year",
        "progress_pct": "Progress %", "status": "Status", "issues": "Data issues",
    }
    df = progress[progress["indicator_code"] == indicator][list(cols)].rename(columns=cols)
    order = {s: i for i, s in enumerate(STATUS_ORDER)}
    df = df.assign(_o=df["Status"].map(order)).sort_values(["_o", "Country"]).drop(columns="_o")
    for c in ["Baseline", "Latest", "Expected now"]:
        df[c] = df[c].round(1)
    for c in ["Baseline year", "Latest year", "Target year"]:
        df[c] = df[c].astype("Int64").astype(str).replace("<NA>", "")
    return df.astype(object).where(df.notna(), "")
