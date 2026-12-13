-- 06_airports.sql
-- Question: which UK airports are most and least punctual this year, and who has moved up or down?
-- Technique: conditional aggregation (FILTER) to put this year and last year side by side,
-- then RANK() for the league table and the change in rank.

WITH latest AS (SELECT max(month) AS m FROM flights),
period AS (                       -- this year to date, and the same months last year
    SELECT f.*,
           CASE WHEN year(month) = year(latest.m) THEN 'this_year' ELSE 'last_year' END AS period
    FROM flights f, latest
    WHERE year(month) IN (year(latest.m), year(latest.m) - 1)
      AND month(month) <= month(latest.m)
),
by_airport AS (
    SELECT
        airport,
        sum(flights)        FILTER (WHERE period = 'this_year')                                AS flights,
        100.0 * sum(on_time) FILTER (WHERE period = 'this_year')
              / sum(flights) FILTER (WHERE period = 'this_year')                               AS on_time_pct,
        100.0 * sum(on_time) FILTER (WHERE period = 'last_year')
              / sum(flights) FILTER (WHERE period = 'last_year')                               AS on_time_pct_last_year,
        sum(delay_minutes) FILTER (WHERE period = 'this_year')
              / sum(matched) FILTER (WHERE period = 'this_year')                               AS avg_delay_mins,
        100.0 * sum(cancelled) FILTER (WHERE period = 'this_year')
              / sum(flights) FILTER (WHERE period = 'this_year')                               AS cancelled_pct
    FROM period
    GROUP BY airport
    HAVING sum(flights) FILTER (WHERE period = 'this_year') >= 5000      -- leave out the smallest airports
)
SELECT
    RANK() OVER (ORDER BY on_time_pct DESC)                                AS rank,
    RANK() OVER (ORDER BY on_time_pct_last_year DESC)                      AS rank_last_year,
    airport,
    flights,
    round(on_time_pct, 1)                                                  AS on_time_pct,
    round(on_time_pct - on_time_pct_last_year, 1)                          AS change_pts,
    round(avg_delay_mins, 1)                                               AS avg_delay_mins,
    round(cancelled_pct, 2)                                                AS cancelled_pct
FROM by_airport
ORDER BY rank;
