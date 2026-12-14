-- 09_summer_routes.sql
-- Question: which busy routes were the worst bets for an on-time flight this summer (June to August)?
-- A route is a UK airport and a destination, both directions and all airlines combined.

WITH latest AS (SELECT max(month) AS m FROM flights),
summer AS (
    SELECT airport, destination, country,
           sum(flights)                                     AS flights,
           100.0 * sum(on_time) / sum(flights)              AS on_time_pct,
           sum(delay_minutes) / nullif(sum(matched), 0)     AS avg_delay_mins,
           100.0 * sum(late_61_180 + late_over_180) / sum(flights) AS over_1h_late_pct,
           count(DISTINCT airline_group)                    AS airlines
    FROM flights, latest
    WHERE year(month) = year(latest.m) AND month(month) BETWEEN 6 AND 8
    GROUP BY airport, destination, country
    HAVING sum(flights) >= 500                               -- busy routes only
)
SELECT
    RANK() OVER (ORDER BY on_time_pct)        AS worst_rank,
    airport, destination, country, flights, airlines,
    round(on_time_pct, 1)                     AS on_time_pct,
    round(avg_delay_mins, 1)                  AS avg_delay_mins,
    round(over_1h_late_pct, 1)                AS over_1h_late_pct
FROM summer
ORDER BY worst_rank;
