import duckdb
import pytest

from punctuality import data, db

FLIGHTS = """
CREATE TABLE flights AS SELECT * FROM (VALUES
  -- month, airport, destination, direction, airline_group, flights, on_time, matched, cancelled, delay_minutes
  ('2026-01-01'::DATE, 'A', 'X', 'Departure', 'Big',   100,  90, 100, 0,  500.0),
  ('2026-01-01'::DATE, 'A', 'X', 'Departure', 'Small',  10,   1,  10, 0, 3000.0),
  ('2026-01-01'::DATE, 'A', 'X', 'Departure', 'Other',  20,  10,  20, 0,  800.0)
) t(month, airport, destination, direction, airline_group, flights, on_time, matched, cancelled, delay_minutes)
"""


def test_totals_are_pooled_counts_not_averaged_percentages():
    con = duckdb.connect()
    con.execute(FLIGHTS)
    pooled = con.execute("SELECT 100.0 * sum(on_time) / sum(flights) FROM flights").fetchone()[0]
    averaged = con.execute("SELECT avg(100.0 * on_time / flights) FROM flights").fetchone()[0]
    assert pooled == pytest.approx(100 * 101 / 130)
    assert abs(pooled - averaged) > 10      # averaging percentages would badly overweight the small airline


def test_csv_encoding_is_normalised():
    assert data.to_utf8("DAN AIR S.R.L".encode("cp1252")) == b"DAN AIR S.R.L"
    assert data.to_utf8("Zürich".encode("cp1252")).decode("utf-8") == "Zürich"
    assert data.to_utf8("﻿run_date".encode("utf-8")) == b"run_date"      # byte-order mark dropped


@pytest.fixture(scope="module")
def loaded():
    if not any(db.ROOT.joinpath("data", "raw").glob("*_arr_dep.csv")):
        pytest.skip("raw CAA files not downloaded")
    con = db.connect(":memory:")
    db.run_file(con, "01_load.sql")
    return con


def test_data_reconciles_with_the_caa_totals(loaded):
    assert db.run_file(loaded, "02_checks.sql").empty


def test_every_analysis_query_runs(loaded):
    db.run_file(loaded, "02_checks.sql")
    for f in db.analysis_files():
        assert len(db.run_file(loaded, f)) > 0, f
