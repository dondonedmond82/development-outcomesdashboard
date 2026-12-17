"""Synthetic sample data, so the project runs without internet access.

The values are made up. They follow plausible trends and include gaps, outliers and
breaks in series so the quality checks have something to find.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import Settings


def generate_sample(settings: Settings, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    years = np.arange(settings.start_year, settings.end_year + 1)
    rows = []

    for _, ind in settings.indicators.iterrows():
        for code, name in settings.countries.items():
            start = rng.uniform(5, 60)
            slope = rng.normal(0.8, 0.7)
            if ind["direction"] == "down":
                start = rng.uniform(3, 35)
                slope = rng.normal(-0.15, 0.3)
            values = start + slope * (years - years[0]) + rng.normal(0, 1.2, len(years))

            # Occasional break in series (e.g. a change of survey method)
            if rng.random() < 0.08:
                cut = rng.integers(5, len(years) - 3)
                values[cut:] += rng.choice([-1, 1]) * rng.uniform(12, 20)

            # Occasional outlier
            if rng.random() < 0.08:
                values[rng.integers(0, len(years))] *= rng.uniform(1.8, 2.5)

            values = np.clip(values, 0, 100)

            # Missing years: some series are sparse, most are fairly complete
            keep_share = rng.choice([0.95, 0.8, 0.5, 0.2], p=[0.5, 0.3, 0.15, 0.05])
            mask = rng.random(len(years)) < keep_share

            for year, value, keep in zip(years, values, mask):
                rows.append(
                    {
                        "country_code": code,
                        "country_name": name,
                        "indicator_code": ind["code"],
                        "year": int(year),
                        "value": round(float(value), 2) if keep else np.nan,
                    }
                )
    return pd.DataFrame(rows)
