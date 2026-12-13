-- 03_reconciliation_summary.sql
-- How closely my figures match the CAA's published airport totals (quoted in the README).
SELECT
    count(*)                                                                   AS airport_months,
    count(*) FILTER (WHERE my_flights = caa_flights)                           AS exact_flight_count,
    round(100.0 * sum(my_flights) / sum(caa_flights), 3)                       AS my_share_of_caa_flights_pct,
    count(*) FILTER (WHERE abs(my_on_time - caa_on_time) <= 0.5)               AS on_time_within_half_point,
    round(max(abs(my_on_time - caa_on_time)), 2)                               AS largest_on_time_gap_pts,
    round(max(abs(my_delay - caa_delay)), 2)                                   AS largest_delay_gap_mins
FROM reconciliation;
