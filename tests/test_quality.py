import numpy as np
import pandas as pd

from pipeline import quality


def series(values, start=2000):
    return pd.Series(values, index=range(start, start + len(values)), dtype=float)


def test_full_steady_series_is_ok():
    s = series(np.linspace(20, 44, 25))
    res = quality.check_series(s, 2000, 2024)
    assert res["coverage"] == 1.0
    assert res["missing_years"] == 0
    assert res["quality_flag"] == "ok"


def test_empty_series_fails():
    s = series([np.nan] * 25)
    res = quality.check_series(s, 2000, 2024)
    assert res["quality_flag"] == "fail"
    assert "no data" in res["issues"]


def test_low_coverage_and_out_of_date():
    values = [10, 11, np.nan, 12] + [np.nan] * 21
    res = quality.check_series(series(values), 2000, 2024)
    assert "low coverage" in res["issues"]
    assert "data out of date" in res["issues"]


def test_outlier_is_found():
    values = list(np.linspace(20, 44, 25))
    values[10] = 90
    assert quality.find_outliers(series(values)) == [2010]


def test_trend_is_not_an_outlier():
    assert quality.find_outliers(series(np.linspace(5, 95, 25))) == []


def test_break_in_series_is_found():
    values = list(np.linspace(20, 30, 25))
    values = [v + (18 if i >= 12 else 0) for i, v in enumerate(values)]
    assert quality.find_breaks(series(values)) == [2012]


def test_single_spike_is_not_a_break():
    values = list(np.linspace(20, 30, 25))
    values[12] += 30
    s = series(values)
    outliers = quality.find_outliers(s)
    assert quality.find_breaks(s, outliers=outliers) == []
