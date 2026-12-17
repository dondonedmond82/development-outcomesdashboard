import numpy as np
import pandas as pd

from pipeline import targets

CFG = {"baseline_year": 2015, "baseline_window": 2, "target_year": 2030, "target": 100}


def series(mapping):
    return pd.Series(mapping, dtype=float)


def test_on_track():
    # 50 in 2015 -> needs 75 by 2022.5; 80 in 2023 is ahead of the path
    res = targets.assess(series({2015: 50, 2023: 80}), CFG, "up")
    assert res["status"] == targets.ON_TRACK
    assert res["progress_pct"] == 60.0


def test_off_track():
    res = targets.assess(series({2015: 50, 2023: 55}), CFG, "up")
    assert res["status"] == targets.OFF_TRACK


def test_achieved():
    res = targets.assess(series({2015: 50, 2023: 100}), CFG, "up")
    assert res["status"] == targets.ACHIEVED


def test_lower_is_better():
    cfg = {**CFG, "target": 5}
    on = targets.assess(series({2015: 20, 2023: 10}), cfg, "down")
    off = targets.assess(series({2015: 20, 2023: 19}), cfg, "down")
    assert on["status"] == targets.ON_TRACK
    assert off["status"] == targets.OFF_TRACK


def test_baseline_uses_closest_year_in_window():
    res = targets.assess(series({2013: 40, 2016: 45, 2022: 60}), CFG, "up")
    assert res["baseline_year"] == 2016


def test_no_baseline_means_insufficient_data():
    res = targets.assess(series({2005: 40, 2022: 60}), CFG, "up")
    assert res["status"] == targets.NO_DATA


def test_no_data_after_baseline():
    res = targets.assess(series({2015: 40, 2016: np.nan}), CFG, "up")
    assert res["status"] == targets.NO_DATA


def test_missing_target():
    res = targets.assess(series({2015: 40, 2022: 60}), {"baseline_year": 2015}, "up")
    assert res["status"] == targets.NO_TARGET


def test_country_target_overrides_default():
    cfg = {
        "defaults": {"baseline_year": 2015, "target_year": 2030},
        "indicators": {"X": {"target": 50}},
        "countries": {"RWA": {"X": {"target": 60}}},
    }
    assert targets.target_for(cfg, "X", "RWA")["target"] == 60
    assert targets.target_for(cfg, "X", "KEN")["target"] == 50
