-- 02_checks.sql
-- Reconcile my figures with the CAA's own published airport totals.
-- Every row returned by the final query is a failed check; the pipeline stops unless it returns nothing.
--
-- Why the tolerances are not zero: the CAA's route-level file leaves out a handful of flights that its
-- airport totals include (about 0.06% of all flights), and a few source rows have percentages that do
-- not add up to 100. Both are measured here and reported, rather than hidden.

CREATE OR REPLACE TABLE caa_airport_totals AS
SELECT
    strptime(reporting_period, '%Y%m')::DATE                                AS month,
    trim(reporting_airport)                                                  AS airport,
    (number_flights_matched::INTEGER + actual_flights_unmatched::INTEGER
       + number_flights_cancelled::INTEGER)                                  AS flights,
    flights_more_than_15_minutes_early_percent::DOUBLE
      + flights_15_minutes_early_to_1_minute_early_percent::DOUBLE
      + flights_0_zero_to_15_minutes_late_percent::DOUBLE                    AS on_time_pct,
    average_delay_minutes::DOUBLE                                            AS avg_delay
FROM read_csv('data/raw/*_summary.csv', header = true, skip = 2, all_varchar = true,
              union_by_name = true, normalize_names = true)
WHERE trim(origin_destination) = 'AIRPORT TOTAL'
  AND number_flights_matched::INTEGER + actual_flights_unmatched::INTEGER
      + number_flights_cancelled::INTEGER > 0;

-- My airport totals, built up from the route-level rows, side by side with the CAA's
CREATE OR REPLACE TABLE reconciliation AS
WITH mine AS (
    SELECT month, airport,
           sum(flights)                                  AS flights,
           100.0 * sum(on_time) / sum(flights)           AS on_time_pct,
           sum(delay_minutes) / nullif(sum(matched), 0)  AS avg_delay
    FROM flights
    GROUP BY month, airport
)
SELECT month, airport,
       c.flights AS caa_flights,      m.flights AS my_flights,
       c.on_time_pct AS caa_on_time,  m.on_time_pct AS my_on_time,
       c.avg_delay AS caa_delay,      m.avg_delay AS my_delay
FROM caa_airport_totals c FULL JOIN mine m USING (month, airport);

WITH national AS (
    SELECT month,
           sum(my_flights * my_on_time) / sum(my_flights)    AS mine,
           sum(caa_flights * caa_on_time) / sum(caa_flights) AS caa
    FROM reconciliation GROUP BY month
),
checks AS (
    SELECT 'duplicate rows' AS problem, count(*) AS n FROM (
        SELECT month, airport, destination, airline, direction, service
        FROM flights GROUP BY ALL HAVING count(*) > 1)
  UNION ALL
    SELECT 'months missing between the first and the last',
           datediff('month', min(month), max(month)) + 1 - count(DISTINCT month) FROM flights
  UNION ALL
    SELECT 'more than 0.01% of flights sit on rows whose percentages do not add up to 100',
           (sum(flights) FILTER (WHERE abs(pct_total - 100) > 0.01) > 0.0001 * sum(flights))::INT FROM flights
  UNION ALL
    SELECT 'airport-month in only one of the two sources', count(*)
    FROM reconciliation WHERE caa_flights IS NULL OR my_flights IS NULL
  UNION ALL
    SELECT 'my flights are less than 99.9% of the CAA total', (sum(my_flights) < 0.999 * sum(caa_flights))::INT
    FROM reconciliation
  UNION ALL
    SELECT 'an airport-month differs from the CAA flight count by more than 2.5%', count(*)
    FROM reconciliation WHERE abs(my_flights - caa_flights) > 0.025 * caa_flights
  UNION ALL
    SELECT 'an airport-month with 1,000+ flights differs from the CAA on-time % by more than 1 point', count(*)
    FROM reconciliation WHERE caa_flights >= 1000 AND abs(my_on_time - caa_on_time) > 1
  UNION ALL
    SELECT 'an airport-month differs from the CAA average delay by more than 0.5 minutes', count(*)
    FROM reconciliation WHERE abs(my_delay - caa_delay) > 0.5
  UNION ALL
    SELECT 'the national on-time % differs from the CAA by more than 0.1 points in some month', count(*)
    FROM national WHERE abs(mine - caa) > 0.1
)
SELECT * FROM checks WHERE n > 0;
