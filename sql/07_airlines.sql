-- 07_airlines.sql
-- Question: which airlines are most punctual at UK airports this year?
-- Airlines that file under several company names are combined (see airline_group in 01_load.sql).

WITH latest AS (SELECT max(month) AS m FROM flights),
period AS (
    SELECT f.*, year(month) = year(latest.m) AS this_year
    FROM flights f, latest
    WHERE year(month) IN (year(latest.m), year(latest.m) - 1)
      AND month(month) <= month(latest.m)
),
by_airline AS (
    SELECT
        airline_group                                                                  AS airline,
        sum(flights) FILTER (WHERE this_year)                                          AS flights,
        100.0 * sum(on_time) FILTER (WHERE this_year) / sum(flights) FILTER (WHERE this_year)   AS on_time_pct,
        100.0 * sum(on_time) FILTER (WHERE NOT this_year) / sum(flights) FILTER (WHERE NOT this_year) AS on_time_pct_last_year,
        sum(delay_minutes) FILTER (WHERE this_year) / sum(matched) FILTER (WHERE this_year)     AS avg_delay_mins,
        100.0 * sum(cancelled) FILTER (WHERE this_year) / sum(flights) FILTER (WHERE this_year) AS cancelled_pct,
        1000.0 * sum(late_over_180) FILTER (WHERE this_year) / sum(flights) FILTER (WHERE this_year) AS over_3h_per_1000
    FROM period
    GROUP BY airline_group
    HAVING sum(flights) FILTER (WHERE this_year) >= 5000
)
SELECT
    RANK() OVER (ORDER BY on_time_pct DESC)          AS rank,
    airline,
    flights,
    round(on_time_pct, 1)                            AS on_time_pct,
    round(on_time_pct - on_time_pct_last_year, 1)    AS change_pts,
    round(avg_delay_mins, 1)                         AS avg_delay_mins,
    round(cancelled_pct, 2)                          AS cancelled_pct,
    round(over_3h_per_1000, 1)                       AS over_3h_late_per_1000
FROM by_airline
ORDER BY rank;
