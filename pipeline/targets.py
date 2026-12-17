"""Track progress against baselines and targets."""

from __future__ import annotations

import math

import pandas as pd

ON_TRACK = "on track"
OFF_TRACK = "off track"
ACHIEVED = "achieved"
NO_DATA = "insufficient data"
NO_TARGET = "no target"

STATUS_ORDER = [ACHIEVED, ON_TRACK, OFF_TRACK, NO_DATA, NO_TARGET]


def target_for(targets_cfg: dict, indicator: str, country: str) -> dict:
    """Combine default, indicator and country settings (most specific wins)."""
    cfg = dict(targets_cfg.get("defaults", {}))
    cfg.update((targets_cfg.get("indicators") or {}).get(indicator, {}) or {})
    country_cfg = ((targets_cfg.get("countries") or {}).get(country) or {}).get(indicator) or {}
    cfg.update(country_cfg)
    return cfg


def find_baseline(series: pd.Series, baseline_year: int, window: int) -> tuple[int, float] | None:
    """The value closest to the baseline year, within +/- window years (earlier year wins ties)."""
    s = series.dropna()
    candidates = [y for y in s.index if abs(y - baseline_year) <= window]
    if not candidates:
        return None
    year = min(candidates, key=lambda y: (abs(y - baseline_year), y))
    return int(year), float(s.loc[year])


def assess(series: pd.Series, cfg: dict, direction: str) -> dict:
    """Progress of one country on one indicator."""
    target = cfg.get("target")
    target_year = cfg.get("target_year")
    baseline_year = cfg.get("baseline_year")
    window = int(cfg.get("baseline_window", 2))

    result = {
        "baseline_year": None, "baseline_value": None,
        "latest_year": None, "latest_value": None,
        "target_value": target, "target_year": target_year,
        "expected_value": None, "progress_pct": None, "status": NO_DATA,
    }
    if target is None or target_year is None or baseline_year is None:
        result["status"] = NO_TARGET
        return result

    s = series.dropna()
    if not s.empty:
        latest_year = int(s.index.max())
        result.update(latest_year=latest_year, latest_value=float(s.loc[latest_year]))

    base = find_baseline(series, int(baseline_year), window)
    if base is None or s.empty:
        return result
    b_year, b_value = base
    result.update(baseline_year=b_year, baseline_value=b_value)

    latest_year, latest_value = result["latest_year"], result["latest_value"]
    sign = 1 if direction == "up" else -1

    # Already at or past the target
    if sign * (latest_value - target) >= 0:
        result.update(status=ACHIEVED, progress_pct=100.0, expected_value=target)
        return result

    if latest_year <= b_year:
        return result  # no data after the baseline: cannot judge progress

    # Straight-line path from baseline to target
    span = int(target_year) - b_year
    share_of_time = min(max((latest_year - b_year) / span, 0.0), 1.0) if span > 0 else 1.0
    expected = b_value + (target - b_value) * share_of_time
    gap = target - b_value
    progress = (latest_value - b_value) / gap * 100 if not math.isclose(gap, 0.0) else 100.0

    status = ON_TRACK if sign * (latest_value - expected) >= 0 else OFF_TRACK
    result.update(
        expected_value=round(expected, 2),
        progress_pct=round(progress, 1),
        status=status,
    )
    return result


def track_targets(obs: pd.DataFrame, targets_cfg: dict) -> pd.DataFrame:
    """Progress results for every country and indicator."""
    rows = []
    keys = ["country_code", "country_name", "area", "area_label",
            "indicator_code", "indicator_name", "direction"]
    for key, group in obs.groupby(keys, dropna=False):
        meta = dict(zip(keys, key))
        cfg = target_for(targets_cfg, meta["indicator_code"], meta["country_code"])
        series = group.set_index("year")["value"]
        rows.append({**meta, **assess(series, cfg, meta["direction"])})
    return pd.DataFrame(rows)


def status_summary(progress: pd.DataFrame) -> pd.DataFrame:
    """Number of countries in each status, per indicator."""
    table = (
        progress.groupby(["area_label", "indicator_code", "indicator_name", "status"])
        .size()
        .unstack("status", fill_value=0)
    )
    for status in STATUS_ORDER:
        if status not in table.columns:
            table[status] = 0
    return table[STATUS_ORDER].reset_index()
