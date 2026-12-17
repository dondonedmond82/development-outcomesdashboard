import pandas as pd
import pytest

from pipeline import extract, load, run, sample, transform
from pipeline.config import load_settings


@pytest.fixture(scope="module")
def settings():
    return load_settings()


def test_config_loads(settings):
    assert len(settings.countries) == 48
    assert set(settings.indicators["area"]) == {"education", "jobs", "climate", "gender", "youth"}


def test_parse_api_records():
    records = [
        {"indicator": {"id": "EG.ELC.ACCS.ZS"}, "country": {"id": "CF", "value": "Central African Republic"},
         "countryiso3code": "CAF", "date": "2022", "value": 15.7},
        {"indicator": {"id": "EG.ELC.ACCS.ZS"}, "country": {"id": "CF", "value": "Central African Republic"},
         "countryiso3code": "CAF", "date": "2021", "value": None},
    ]
    df = extract.parse_records(records)
    assert list(df.columns) == extract.COLUMNS
    assert df.loc[0, "year"] == 2022 and df.loc[0, "value"] == 15.7
    assert pd.isna(df.loc[1, "value"])


def test_clean_fills_every_year(settings):
    raw = sample.generate_sample(settings)
    obs = transform.clean_observations(raw, settings)
    years = settings.end_year - settings.start_year + 1
    assert len(obs) == len(settings.countries) * len(settings.indicator_codes) * years
    assert obs["area"].notna().all()


def test_full_pipeline_with_duckdb(settings, tmp_path, monkeypatch):
    url = f"duckdb:///{tmp_path / 'test.duckdb'}"
    monkeypatch.setenv("DATABASE_URL", url)
    assert run.main(["--sample"]) == 0
    tables = load.read_all(url)
    assert set(tables) == set(load.TABLES)
    assert len(tables["progress"]) == len(settings.countries) * len(settings.indicator_codes)
    assert tables["refresh_log"]["source"].iloc[0].startswith("sample")
