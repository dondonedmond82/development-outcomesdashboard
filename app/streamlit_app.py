"""Streamlit dashboard.

Run from the project folder:
    streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st  # noqa: E402

from app import charts  # noqa: E402

st.set_page_config(page_title="Development Outcomes Dashboard", layout="wide")


@st.cache_data(ttl=3600)
def get_data():
    return charts.load_data()


try:
    data = get_data()
except FileNotFoundError as exc:
    st.error(str(exc))
    st.stop()

obs, progress, quality = data["observations"], data["progress"], data["quality"]
indicators, regional, refresh = data["indicators"], data["regional"], data["refresh_log"].iloc[0]
countries = (obs[["country_code", "country_name"]].drop_duplicates()
             .set_index("country_code")["country_name"].to_dict())

st.title("Development Outcomes Indicator Dashboard")
st.caption(f"Sub-Saharan Africa · {refresh['start_year']}–{refresh['end_year']} · "
           f"Source: {refresh['source']} · Last refresh: {refresh['refreshed_at']}")

with st.sidebar:
    st.header("Filters")
    areas = indicators[["area", "area_label"]].drop_duplicates()
    area = st.selectbox("Outcome area", areas["area"], format_func=lambda a:
                        areas.set_index("area").loc[a, "area_label"])
    area_inds = indicators[indicators["area"] == area]
    indicator = st.selectbox("Indicator", area_inds["code"],
                             format_func=lambda c: area_inds.set_index("code").loc[c, "name"])
    default = [c for c in ["CAF", "CMR", "KEN", "SEN", "RWA"] if c in countries]
    chosen = st.multiselect("Countries", sorted(countries, key=countries.get), default=default,
                            format_func=countries.get)
    if st.button("Reload data"):
        get_data.clear()
        st.rerun()

prog = progress[progress["indicator_code"] == indicator]
counts = prog["status"].value_counts()
c1, c2, c3, c4 = st.columns(4)
c1.metric("On track or achieved", int(counts.get("on track", 0) + counts.get("achieved", 0)))
c2.metric("Off track", int(counts.get("off track", 0)))
c3.metric("Insufficient data", int(counts.get("insufficient data", 0)))
c4.metric("Average data coverage",
          f"{quality.loc[quality['indicator_code'] == indicator, 'coverage'].mean():.0%}")

tab1, tab2, tab3 = st.tabs(["Trends and targets", "Progress overview", "Data quality"])

with tab1:
    if chosen:
        st.plotly_chart(charts.trend_chart(obs, regional, progress, indicator, chosen),
                        use_container_width=True)
        st.caption("Dashed lines show each country's straight-line path from its baseline "
                   "to the target (star).")
    else:
        st.info("Choose at least one country in the sidebar.")
    st.dataframe(charts.progress_table(progress, indicator), use_container_width=True,
                 hide_index=True)

with tab2:
    st.plotly_chart(charts.status_chart(progress, area), use_container_width=True)

with tab3:
    st.plotly_chart(charts.coverage_heatmap(quality, indicators, countries),
                    use_container_width=True)
    summary = data["quality_summary"].merge(indicators[["code", "name"]],
                                            left_on="indicator_code", right_on="code")
    st.dataframe(summary.drop(columns="code"), use_container_width=True, hide_index=True)
    flagged = quality[quality["indicator_code"] == indicator]
    flagged = flagged[flagged["quality_flag"] != "ok"].assign(
        country=lambda d: d["country_code"].map(countries))
    st.subheader("Countries with data issues for this indicator")
    st.dataframe(flagged[["country", "coverage", "latest_year", "outlier_years",
                          "break_years", "issues"]], use_container_width=True, hide_index=True)
