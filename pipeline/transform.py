"""Clean the raw data and attach outcome areas."""

from __future__ import annotations

import pandas as pd

from .config import Settings


def clean_observations(raw: pd.DataFrame, settings: Settings) -> pd.DataFrame:
    """Keep the configured countries, indicators and years; one row per country, indicator and year.

    Missing years are kept as empty values so the quality checks can count them.
    """
    df = raw.copy()
    df = df[df["country_code"].isin(settings.countries)]
    df = df[df["indicator_code"].isin(settings.indicator_codes)]
    df = df[df["year"].between(settings.start_year, settings.end_year)]
    df["value"] = pd.to_numeric(df["value"], errors="coerce")

    # Drop duplicate rows, keeping the last one returned
    df = df.drop_duplicates(["country_code", "indicator_code", "year"], keep="last")

    # Fill in every country x indicator x year so gaps are explicit
    full_index = pd.MultiIndex.from_product(
        [list(settings.countries), settings.indicator_codes,
         range(settings.start_year, settings.end_year + 1)],
        names=["country_code", "indicator_code", "year"],
    )
    df = (
        df.set_index(["country_code", "indicator_code", "year"])[["value"]]
        .reindex(full_index)
        .reset_index()
    )
    df["country_name"] = df["country_code"].map(settings.countries)

    meta = settings.indicators.rename(columns={"code": "indicator_code", "name": "indicator_name"})
    df = df.merge(meta, on="indicator_code", how="left")
    cols = ["country_code", "country_name", "area", "area_label", "indicator_code",
            "indicator_name", "unit", "direction", "year", "value"]
    return df[cols].sort_values(["indicator_code", "country_code", "year"]).reset_index(drop=True)


def regional_aggregate(obs: pd.DataFrame) -> pd.DataFrame:
    """Simple (unweighted) median across countries, per indicator and year."""
    agg = (
        obs.dropna(subset=["value"])
        .groupby(["indicator_code", "year"], as_index=False)
        .agg(median_value=("value", "median"), countries_reporting=("country_code", "nunique"))
    )
    return agg
