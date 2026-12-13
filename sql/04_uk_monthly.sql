-- 04_uk_monthly.sql
-- Question: month by month, how punctual are flights at UK airports, and is it better than a year ago?
-- Technique: aggregate counts, then LAG(..., 12) over the months to compare with the same month last year.
-- Note: a flight between two UK airports is counted at both (a departure at one, an arrival at the other),
-- so the unit is "flights at UK airports", as in the CAA's own statistics.

WITH monthly AS (
    SELECT
        month,
        sum(flights)                                        AS flights,
        100.0 * sum(on_time)       / sum(flights)           AS on_time_pct,
        100.0 * sum(cancelled)     / sum(flights)           AS cancelled_pct,
        100.0 * sum(late_over_180) / sum(flights)           AS over_3h_late_pct,
        sum(delay_minutes) / sum(matched)                   AS avg_delay_mins
    FROM flights
    GROUP BY month
)
SELECT
    month,
    flights,
    round(on_time_pct, 2)                                           AS on_time_pct,
    round(on_time_pct - LAG(on_time_pct, 12) OVER (ORDER BY month), 2) AS on_time_change_vs_last_year,
    round(avg_delay_mins, 1)                                        AS avg_delay_mins,
    round(cancelled_pct, 2)                                         AS cancelled_pct,
    round(over_3h_late_pct, 2)                                      AS over_3h_late_pct,
    -- a rolling 12-month figure smooths out the seasons
    round(sum(on_time_pct * flights) OVER w / sum(flights) OVER w, 2) AS on_time_pct_rolling_12m
FROM monthly
WINDOW w AS (ORDER BY month ROWS BETWEEN 11 PRECEDING AND CURRENT ROW)
ORDER BY month;
