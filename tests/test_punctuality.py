import duckdb
import pytest

from punctuality import data, db


def _run(sql_files, setup_sql):
    con = duckdb.connect()
    con.execute(setup_sql)
    out = None
    for f in sql_files:
        out = db.run_file(con, f) if (db.SQL / f).exists() else con.sql(f).df()
    return con, out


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


def test_like_for_like_compares_each_airline_with_the_others_on_the_same_route():
    con = duckdb.connect()
    con.execute(FLIGHTS)
    out = con.sql("""
        SELECT airline_group,
               100.0 * on_time / flights                                         AS own,
               100.0 * (sum(on_time) OVER r - on_time) / (sum(flights) OVER r - flights) AS rivals
        FROM flights WINDOW r AS (PARTITION BY month, airport, destination, direction)
        ORDER BY airline_group""").df().set_index("airline_group")
    assert out.loc["Big", "rivals"] == pytest.approx(100 * 11 / 30)      # Small + Other only, never itself
    assert out.loc["Small", "rivals"] == pytest.approx(100 * 100 / 120)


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


def test_app_runs():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file("../app.py", default_timeout=60).run()
    assert not at.exception
    html = " ".join(m.value for m in at.markdown)
    assert "Which UK airports and airlines run on time?" in html and html.count('class="kpi"') >= 4
    assert len(at.tabs) == 5
