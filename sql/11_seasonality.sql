-- 11_seasonality.sql
-- Question: how much worse is summer than winter, and is the pattern the same every year?
-- Technique: PIVOT turns years into columns, giving one row per calendar month.

WITH m AS (
    SELECT year(month) AS year, month(month) AS month_no, strftime(month, '%b') AS month_name,
           100.0 * sum(on_time) / sum(flights) AS on_time_pct
    FROM flights
    GROUP BY ALL
)
PIVOT (SELECT month_no, month_name, year, round(on_time_pct, 1) AS on_time_pct FROM m)
ON year USING first(on_time_pct)
ORDER BY month_no;
