-- 12_countries.sql
-- Question: are flights to some countries much less punctual than others?
-- Delays often start at the other end (air traffic control strikes, congested airspace, crowded airports).

WITH latest AS (SELECT max(month) AS m FROM flights)
SELECT
    country,
    sum(flights)                                        AS flights,
    round(100.0 * sum(on_time) / sum(flights), 1)       AS on_time_pct,
    round(sum(delay_minutes) / sum(matched), 1)         AS avg_delay_mins,
    round(100.0 * sum(cancelled) / sum(flights), 2)     AS cancelled_pct
FROM flights, latest
WHERE year(month) = year(latest.m)
GROUP BY country
HAVING sum(flights) >= 10000
ORDER BY on_time_pct;
