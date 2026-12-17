"""Save and read tables in DuckDB (default) or PostgreSQL."""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

from .config import PROJECT_ROOT

DEFAULT_DUCKDB = PROJECT_ROOT / "data" / "outcomes.duckdb"
TABLES = ["observations", "indicators", "quality", "quality_summary",
          "progress", "regional", "refresh_log"]


def database_url() -> str:
    """DATABASE_URL if set (postgresql://... or duckdb:///path), otherwise the local DuckDB file."""
    return os.environ.get("DATABASE_URL", f"duckdb:///{DEFAULT_DUCKDB}")


def _is_postgres(url: str) -> bool:
    return url.startswith(("postgresql://", "postgres://", "postgresql+"))


def _duckdb_path(url: str) -> Path:
    return Path(url.removeprefix("duckdb:///"))


def save_tables(tables: dict[str, pd.DataFrame], url: str | None = None) -> None:
    url = url or database_url()
    if _is_postgres(url):
        from sqlalchemy import create_engine

        engine = create_engine(url.replace("postgres://", "postgresql://", 1))
        with engine.begin() as conn:
            for name, df in tables.items():
                df.to_sql(name, conn, if_exists="replace", index=False)
        engine.dispose()
        return

    import duckdb

    path = _duckdb_path(url)
    path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(path)) as con:
        for name, df in tables.items():
            con.register("tmp_df", df)
            con.execute(f'CREATE OR REPLACE TABLE "{name}" AS SELECT * FROM tmp_df')
            con.unregister("tmp_df")


def read_table(name: str, url: str | None = None) -> pd.DataFrame:
    if name not in TABLES:
        raise ValueError(f"Unknown table: {name}")
    url = url or database_url()
    if _is_postgres(url):
        from sqlalchemy import create_engine

        engine = create_engine(url.replace("postgres://", "postgresql://", 1))
        try:
            return pd.read_sql_table(name, engine)
        finally:
            engine.dispose()

    import duckdb

    path = _duckdb_path(url)
    if not path.exists():
        raise FileNotFoundError(
            f"No database at {path}. Run `python -m pipeline.run` (or add --sample) first."
        )
    with duckdb.connect(str(path), read_only=True) as con:
        return con.execute(f'SELECT * FROM "{name}"').df()


def read_all(url: str | None = None) -> dict[str, pd.DataFrame]:
    return {name: read_table(name, url) for name in TABLES}
