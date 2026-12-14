-- 10_worst_route_per_airport.sql
-- Question: at each airport, which busy route had the worst summer?
-- Technique: ROW_NUMBER() partitioned by airport, kept to the first row with QUALIFY.

WITH latest AS (SELECT max(month) AS m FROM flights),
summer AS (
    SELECT airport, destination,
           sum(flights)                         AS flights,
           100.0 * sum(on_time) / sum(flights)  AS on_time_pct
    FROM flights, latest
    WHERE year(month) = year(latest.m) AND month(month) BETWEEN 6 AND 8
    GROUP BY airport, destination
    HAVING sum(flights) >= 200
),
airport_avg AS (
    SELECT airport, 100.0 * sum(on_time) / sum(flights) AS airport_on_time_pct
    FROM flights, latest
    WHERE year(month) = year(latest.m) AND month(month) BETWEEN 6 AND 8
    GROUP BY airport
)
SELECT s.airport, s.destination AS worst_route, s.flights,
       round(s.on_time_pct, 1)           AS route_on_time_pct,
       round(a.airport_on_time_pct, 1)   AS airport_on_time_pct
FROM summer s JOIN airport_avg a USING (airport)
QUALIFY ROW_NUMBER() OVER (PARTITION BY s.airport ORDER BY s.on_time_pct) = 1
ORDER BY route_on_time_pct;
