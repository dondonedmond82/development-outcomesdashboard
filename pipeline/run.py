"""Run the whole pipeline: extract -> clean -> quality checks -> targets -> save.

Usage:
    python -m pipeline.run            # download live data from the World Bank API
    python -m pipeline.run --sample   # use synthetic sample data (no internet needed)
"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime, timezone

import pandas as pd

from . import extract, load, quality, sample, targets, transform
from .config import load_settings

log = logging.getLogger("pipeline")


def build_tables(raw: pd.DataFrame, settings, source: str) -> dict[str, pd.DataFrame]:
    obs = transform.clean_observations(raw, settings)
    qc = quality.run_quality_checks(obs, settings.start_year, settings.end_year)
    progress = targets.track_targets(obs, settings.targets)
    # Add quality flags to the progress table so the dashboard can warn users
    progress = progress.merge(
        qc[["country_code", "indicator_code", "quality_flag", "issues"]],
        on=["country_code", "indicator_code"], how="left",
    )
    refresh = pd.DataFrame([{
        "refreshed_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "source": source,
        "countries": len(settings.countries),
        "indicators": len(settings.indicator_codes),
        "start_year": settings.start_year,
        "end_year": settings.end_year,
        "values": int(obs["value"].notna().sum()),
    }])
    return {
        "observations": obs,
        "indicators": settings.indicators,
        "quality": qc,
        "quality_summary": quality.summarise_quality(qc),
        "progress": progress,
        "regional": transform.regional_aggregate(obs),
        "refresh_log": refresh,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Refresh the development outcomes database.")
    parser.add_argument("--sample", action="store_true",
                        help="use synthetic sample data instead of the World Bank API")
    parser.add_argument("--fallback-to-sample", action="store_true",
                        help="use sample data if the API cannot be reached")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    settings = load_settings()

    if args.sample:
        raw, source = sample.generate_sample(settings), "sample data (synthetic)"
    else:
        try:
            raw = extract.fetch_all(settings.indicator_codes, list(settings.countries),
                                    settings.start_year, settings.end_year)
            source = "World Bank Data API (WDI)"
        except extract.ExtractError as exc:
            if not args.fallback_to_sample:
                log.error("%s\nTip: run with --sample to use synthetic data.", exc)
                return 1
            log.warning("%s -- using sample data instead.", exc)
            raw, source = sample.generate_sample(settings), "sample data (synthetic)"

    tables = build_tables(raw, settings, source)
    load.save_tables(tables)

    counts = tables["progress"]["status"].value_counts().to_dict()
    log.info("Saved %d tables to %s", len(tables), load.database_url())
    log.info("Source: %s | values: %d | status counts: %s",
             source, tables["refresh_log"]["values"].iloc[0], counts)
    return 0


if __name__ == "__main__":
    sys.exit(main())
