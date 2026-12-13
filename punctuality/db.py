"""Run the SQL files in order against a DuckDB database. The analysis itself lives in sql/."""
import os
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SQL = ROOT / "sql"
DB = ROOT / "data" / "punctuality.duckdb"
FLIGHTS_PARQUET = ROOT / "data" / "processed" / "flights.parquet"


def connect(path=DB):
    os.chdir(ROOT)                       # the SQL reads data/raw/... relative to the project root
    return duckdb.connect(str(path))


def run_file(con, name: str) -> pd.DataFrame:
    """Execute a .sql file; return the result of its final statement."""
    script = (SQL / name).read_text(encoding="utf-8")
    rel = con.sql(script)
    return rel.df() if rel is not None else pd.DataFrame()


def analysis_files():
    return sorted(p.name for p in SQL.glob("*.sql") if p.name[:2].isdigit() and int(p.name[:2]) >= 4)
