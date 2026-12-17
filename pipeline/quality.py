"""Indicator quality checks: coverage, missing values, outliers and breaks in series."""

from __future__ import annotations

import numpy as np
import pandas as pd

# Thresholds (change them here if needed)
MIN_COVERAGE = 0.6          # share of years with data
OUTLIER_Z = 3.5             # modified z-score above which a value is an outlier
BREAK_FACTOR = 5.0          # a jump this many times the typical yearly change is a break
BREAK_MIN_JUMP = 5.0        # ... and at least this many units
RECENT_YEARS = 5            # the latest value should be no older than this


def modified_z_scores(values: np.ndarray) -> np.ndarray:
    """Robust z-scores based on the median and the median absolute deviation (MAD)."""
    values = np.asarray(values, dtype=float)
    median = np.median(values)
    mad = np.median(np.abs(values - median))
    if mad == 0:
        return np.zeros_like(values)
    return 0.6745 * (values - median) / mad


def find_outliers(series: pd.Series, threshold: float = OUTLIER_Z) -> list[int]:
    """Years whose value is far from the rest of the series.

    Uses the residuals around a straight-line trend, so steady growth is not flagged.
    """
    s = series.dropna()
    if len(s) < 5:
        return []
    x = s.index.to_numpy(dtype=float)
    y = s.to_numpy(dtype=float)
    slope, intercept = np.polyfit(x, y, 1)
    residuals = y - (slope * x + intercept)
    z = modified_z_scores(residuals)
    return [int(year) for year, score in zip(s.index, z) if abs(score) > threshold]


def find_breaks(
    series: pd.Series, factor: float = BREAK_FACTOR, min_jump: float = BREAK_MIN_JUMP,
    outliers: list[int] | None = None,
) -> list[int]:
    """Years where the series jumps and stays at a new level (step change).

    A single spike that comes straight back is treated as an outlier, not a break.
    """
    s = series.dropna()
    if outliers:
        s = s.drop(index=[y for y in outliers if y in s.index])
    if len(s) < 5:
        return []
    diffs = s.diff().dropna()
    typical = np.median(np.abs(diffs))
    limit = max(factor * typical, min_jump)
    breaks = []
    years = list(s.index)
    for i in range(1, len(years)):
        jump = s.iloc[i] - s.iloc[i - 1]
        if abs(jump) <= limit:
            continue
        # Confirm the new level holds: compare averages before and after the jump
        before = s.iloc[max(0, i - 3):i].mean()
        after = s.iloc[i:i + 3].mean()
        if abs(after - before) > limit * 0.6:
            breaks.append(int(years[i]))
    return breaks


def check_series(series: pd.Series, start_year: int, end_year: int) -> dict:
    """Run every check on one series (index = year, values = indicator values)."""
    total_years = end_year - start_year + 1
    s = series.reindex(range(start_year, end_year + 1))
    n_values = int(s.notna().sum())
    coverage = n_values / total_years if total_years else 0.0
    latest_year = int(s.last_valid_index()) if n_values else None

    outliers = find_outliers(s)
    breaks = find_breaks(s, outliers=outliers)

    issues = []
    if n_values == 0:
        issues.append("no data")
    else:
        if coverage < MIN_COVERAGE:
            issues.append("low coverage")
        if latest_year is not None and latest_year < end_year - RECENT_YEARS + 1:
            issues.append("data out of date")
        if outliers:
            issues.append("outliers")
        if breaks:
            issues.append("break in series")

    return {
        "years_with_data": n_values,
        "missing_years": total_years - n_values,
        "coverage": round(coverage, 3),
        "latest_year": latest_year,
        "outlier_years": ", ".join(map(str, outliers)),
        "break_years": ", ".join(map(str, breaks)),
        "n_outliers": len(outliers),
        "n_breaks": len(breaks),
        "issues": "; ".join(issues),
        "quality_flag": "ok" if not issues else ("fail" if "no data" in issues else "warning"),
    }


def run_quality_checks(obs: pd.DataFrame, start_year: int, end_year: int) -> pd.DataFrame:
    """Quality results for every country and indicator."""
    results = []
    for (country, indicator), group in obs.groupby(["country_code", "indicator_code"]):
        series = group.set_index("year")["value"]
        res = check_series(series, start_year, end_year)
        res.update({"country_code": country, "indicator_code": indicator})
        results.append(res)
    df = pd.DataFrame(results)
    first = ["country_code", "indicator_code"]
    return df[first + [c for c in df.columns if c not in first]]


def summarise_quality(quality: pd.DataFrame) -> pd.DataFrame:
    """One row per indicator: how good the data is across all countries."""
    return (
        quality.groupby("indicator_code")
        .agg(
            countries=("country_code", "nunique"),
            mean_coverage=("coverage", "mean"),
            countries_no_data=("quality_flag", lambda f: int((f == "fail").sum())),
            countries_with_warnings=("quality_flag", lambda f: int((f == "warning").sum())),
            outliers=("n_outliers", "sum"),
            breaks=("n_breaks", "sum"),
        )
        .reset_index()
        .assign(mean_coverage=lambda d: d["mean_coverage"].round(3))
    )
