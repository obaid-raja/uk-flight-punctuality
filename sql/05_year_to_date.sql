-- 05_year_to_date.sql
-- Question: is this year better or worse than earlier years, comparing the same months?
-- The latest year is incomplete (the CAA publishes about two months behind), so every year is cut to
-- the same calendar months as the latest year: January to September when the latest data is September.

WITH latest AS (SELECT max(month) AS m FROM flights)
SELECT
    year(month)                                                 AS year,
    strftime(min(month), '%b') || ' to ' || strftime(max(month), '%b') AS months,
    sum(flights)                                                AS flights,
    round(100.0 * sum(on_time) / sum(flights), 2)               AS on_time_pct,
    round(sum(delay_minutes) / sum(matched), 1)                 AS avg_delay_mins,
    round(100.0 * sum(cancelled) / sum(flights), 2)             AS cancelled_pct,
    round(100.0 * sum(late_61_180 + late_over_180) / sum(flights), 2) AS over_1h_late_pct,
    round(100.0 * sum(late_over_180) / sum(flights), 2)         AS over_3h_late_pct
FROM flights, latest
WHERE month(month) <= month(latest.m)
GROUP BY year(month)
ORDER BY year;
