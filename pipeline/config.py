"""Load the YAML configuration files."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"


def _read_yaml(name: str, config_dir: Path | None = None) -> dict:
    path = (config_dir or CONFIG_DIR) / name
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


@dataclass
class Settings:
    countries: dict[str, str]
    start_year: int
    end_year: int
    indicators: pd.DataFrame  # one row per indicator: code, name, unit, direction, area, area_label
    targets: dict

    @property
    def indicator_codes(self) -> list[str]:
        return self.indicators["code"].tolist()


def load_indicators(config_dir: Path | None = None) -> pd.DataFrame:
    data = _read_yaml("indicators.yaml", config_dir)
    rows = []
    for area, area_cfg in data["outcome_areas"].items():
        for ind in area_cfg["indicators"]:
            direction = ind.get("direction", "up")
            if direction not in ("up", "down"):
                raise ValueError(f"Indicator {ind['code']}: direction must be 'up' or 'down'")
            rows.append(
                {
                    "code": ind["code"],
                    "name": ind["name"],
                    "unit": ind.get("unit", ""),
                    "direction": direction,
                    "area": area,
                    "area_label": area_cfg.get("label", area.title()),
                }
            )
    df = pd.DataFrame(rows)
    if df["code"].duplicated().any():
        dupes = df.loc[df["code"].duplicated(), "code"].tolist()
        raise ValueError(f"Indicator codes listed twice: {dupes}")
    return df


def load_settings(config_dir: Path | None = None) -> Settings:
    countries_cfg = _read_yaml("countries.yaml", config_dir)
    return Settings(
        countries=countries_cfg["countries"],
        start_year=int(countries_cfg.get("start_year", 2000)),
        end_year=int(countries_cfg.get("end_year", 2024)),
        indicators=load_indicators(config_dir),
        targets=_read_yaml("targets.yaml", config_dir),
    )
