"""Run the SQL pipeline: load, check, analyse, then save tables, charts and headline numbers.

    python run_sql.py              # from the CSVs in data/raw/
    python run_sql.py --download   # fetch the latest CAA files first

Every number comes from a .sql file in sql/. Python only runs the files, saves the results and draws charts.
"""
import argparse
import json

from punctuality import data, db, figures as G

OUT = db.ROOT / "outputs"
TABLES, FIGS = OUT / "tables", OUT / "figures"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--download", action="store_true")
    args = ap.parse_args()
    if args.download:
        data.download()

    db.DB.unlink(missing_ok=True)
    con = db.connect()
    db.run_file(con, "01_load.sql")
    failed = db.run_file(con, "02_checks.sql")
    if len(failed):
        raise SystemExit("Checks failed:\n" + failed.to_string(index=False))
    rec = db.run_file(con, "03_reconciliation_summary.sql").iloc[0]
    print(f"checks passed: {int(rec.exact_flight_count)} of {int(rec.airport_months)} airport-months match the CAA "
          f"exactly; my totals are {rec.my_share_of_caa_flights_pct}% of the CAA's flights")

    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    res = {}
    for f in db.analysis_files():
        name = f[3:-4]
        res[name] = db.run_file(con, f)
        res[name].to_csv(TABLES / f"{name}.csv", index=False)

    # the clean table, for the app (which runs its own SQL on it with DuckDB)
    db.FLIGHTS_PARQUET.parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"COPY (SELECT * EXCLUDE (pct_total) FROM flights ORDER BY month, airport) "
                f"TO '{db.FLIGHTS_PARQUET.as_posix()}' (FORMAT parquet, COMPRESSION zstd)")
    first, latest, n_rows = con.execute("SELECT min(month), max(month), count(*) FROM flights").fetchone()
    con.close()

    ytd = res["year_to_date"].set_index("year")
    ap_ = res["airports"]
    al = res["airlines"].set_index("airline")
    lf = res["like_for_like"].set_index("airline")
    sr = res["summer_routes"]
    ct = res["countries"].set_index("country")
    y0, y1 = ytd.index.min(), ytd.index.max()
    headline = {
        "data_from": str(first), "data_to": str(latest), "rows": int(n_rows),
        "ytd_months": ytd.loc[y1, "months"],
        "on_time_first_year": float(ytd.loc[y0, "on_time_pct"]), "on_time_prev_year": float(ytd.loc[y1 - 1, "on_time_pct"]),
        "on_time_latest": float(ytd.loc[y1, "on_time_pct"]),
        "cancel_prev_year": float(ytd.loc[y1 - 1, "cancelled_pct"]), "cancel_latest": float(ytd.loc[y1, "cancelled_pct"]),
        "over_3h_prev_year": float(ytd.loc[y1 - 1, "over_3h_late_pct"]), "over_3h_latest": float(ytd.loc[y1, "over_3h_late_pct"]),
        "flights_latest_ytd": int(ytd.loc[y1, "flights"]),
        "best_airport": ap_.iloc[0]["airport"], "best_airport_pct": float(ap_.iloc[0]["on_time_pct"]),
        "worst_airport": ap_.iloc[-1]["airport"], "worst_airport_pct": float(ap_.iloc[-1]["on_time_pct"]),
        "worst_airport_change": float(ap_.iloc[-1]["change_pts"]), "airports_ranked": int(len(ap_)),
        "heathrow_pct": float(ap_.set_index("airport").loc["HEATHROW", "on_time_pct"]),
        "gatwick_pct": float(ap_.set_index("airport").loc["GATWICK", "on_time_pct"]),
        **{f"{k}_pct": float(al.loc[v, "on_time_pct"]) for k, v in
           [("easyjet", "easyJet"), ("ryanair", "Ryanair"), ("ba", "British Airways")]},
        **{f"{k}_gap": float(lf.loc[v, "gap_vs_rivals_pts"]) for k, v in
           [("easyjet", "easyJet"), ("ryanair", "Ryanair"), ("ba", "British Airways")]},
        **{f"{k}_shared": float(lf.loc[v, "share_on_shared_routes_pct"]) for k, v in
           [("easyjet", "easyJet"), ("ryanair", "Ryanair"), ("ba", "British Airways")]},
        "worst_route": f"{sr.iloc[0]['airport'].title()} to {sr.iloc[0]['destination'].title()}",
        "worst_route_pct": float(sr.iloc[0]["on_time_pct"]), "busy_summer_routes": int(len(sr)),
        "summer_routes_under_50": int((sr["on_time_pct"] < 50).sum()),
        "greece_pct": float(ct.loc["GREECE", "on_time_pct"]), "uk_domestic_pct": float(ct.loc["UNITED KINGDOM", "on_time_pct"]),
        **{k: (int(v) if float(v).is_integer() else float(v)) for k, v in rec.items()},
    }
    (TABLES / "headline_numbers.json").write_text(json.dumps(headline, indent=2), encoding="utf-8")

    G.seasonality(res["seasonality"], FIGS / "1_seasonality.png")
    G.airports(ap_, FIGS / "2_airports.png")
    G.like_for_like(res["like_for_like"], res["airlines"], FIGS / "3_like_for_like.png")
    G.summer_routes(sr, FIGS / "4_summer_routes.png")
    G.countries(res["countries"], FIGS / "5_countries.png")
    print(json.dumps(headline, indent=2))


if __name__ == "__main__":
    main()
