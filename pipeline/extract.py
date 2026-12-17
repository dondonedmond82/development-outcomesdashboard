"""Download indicators from the World Bank Data API (v2)."""

from __future__ import annotations

import logging
import time

import pandas as pd
import requests

log = logging.getLogger(__name__)

API_URL = "https://api.worldbank.org/v2/country/{countries}/indicator/{indicator}"
COLUMNS = ["country_code", "country_name", "indicator_code", "year", "value"]


class ExtractError(RuntimeError):
    """Raised when the World Bank API cannot be reached or returns an error."""


def _get(session: requests.Session, url: str, params: dict, retries: int = 3) -> list:
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            resp = session.get(url, params=params, timeout=60)
            resp.raise_for_status()
            payload = resp.json()
            # Errors come back as [{"message": [...]}] with HTTP 200
            if isinstance(payload, list) and payload and "message" in payload[0]:
                raise ExtractError(f"API error: {payload[0]['message']}")
            return payload
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
            log.warning("Request failed (attempt %d/%d): %s", attempt, retries, exc)
            time.sleep(2 * attempt)
    raise ExtractError(f"Could not reach the World Bank API: {last_error}")


def parse_records(records: list[dict] | None) -> pd.DataFrame:
    """Turn the API's JSON records into a tidy table."""
    rows = []
    for item in records or []:
        code = item.get("countryiso3code") or item.get("country", {}).get("id")
        rows.append(
            {
                "country_code": code,
                "country_name": item.get("country", {}).get("value"),
                "indicator_code": item.get("indicator", {}).get("id"),
                "year": int(item["date"]),
                "value": item.get("value"),
            }
        )
    df = pd.DataFrame(rows, columns=COLUMNS)
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return df


def fetch_indicator(
    indicator: str,
    countries: list[str],
    start_year: int,
    end_year: int,
    session: requests.Session | None = None,
) -> pd.DataFrame:
    """Download one indicator for a list of countries, following all result pages."""
    session = session or requests.Session()
    url = API_URL.format(countries=";".join(countries), indicator=indicator)
    params = {"format": "json", "date": f"{start_year}:{end_year}", "per_page": 1000, "page": 1}

    frames = []
    while True:
        payload = _get(session, url, params)
        meta, records = payload[0], payload[1] if len(payload) > 1 else []
        frames.append(parse_records(records))
        if params["page"] >= int(meta.get("pages", 1) or 1):
            break
        params["page"] += 1

    df = pd.concat(frames, ignore_index=True)
    log.info("Fetched %s: %d rows", indicator, len(df))
    return df


def fetch_all(
    indicators: list[str], countries: list[str], start_year: int, end_year: int
) -> pd.DataFrame:
    """Download every indicator and return one long table."""
    session = requests.Session()
    frames = [fetch_indicator(code, countries, start_year, end_year, session) for code in indicators]
    return pd.concat(frames, ignore_index=True)
