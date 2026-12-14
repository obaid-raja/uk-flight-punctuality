-- 08_like_for_like.sql
-- Question: is an airline punctual because it is good, or because it flies easy routes from easy airports?
-- Technique: compare each airline only with the OTHER airlines flying the SAME route, from the SAME UK
-- airport, in the SAME direction and month. A window function gives the route's totals; subtracting the
-- airline's own flights leaves "everyone else on that route". The gap is then averaged, weighted by the
-- airline's flights, over the routes where it has competition.

WITH latest AS (SELECT max(month) AS m FROM flights),
cells AS (                             -- one row per airline per route-month-direction, this year to date
    SELECT month, airport, destination, direction, airline_group,
           sum(flights) AS flights, sum(on_time) AS on_time
    FROM flights, latest
    WHERE year(month) = year(latest.m)
    GROUP BY ALL
),
with_route AS (
    SELECT *,
           sum(flights) OVER route - flights   AS others_flights,
           sum(on_time) OVER route - on_time   AS others_on_time
    FROM cells
    WINDOW route AS (PARTITION BY month, airport, destination, direction)
),
contested AS (                          -- routes where both the airline and its rivals have enough flights
    SELECT *,
           100.0 * on_time / flights               AS own_pct,
           100.0 * others_on_time / others_flights AS others_pct
    FROM with_route
    WHERE flights >= 5 AND others_flights >= 5
),
totals AS (
    SELECT airline_group, sum(flights) AS all_flights FROM cells GROUP BY airline_group
)
SELECT
    c.airline_group                                                       AS airline,
    t.all_flights                                                         AS flights,
    sum(c.flights)                                                        AS flights_on_shared_routes,
    round(100.0 * sum(c.flights) / t.all_flights, 1)                      AS share_on_shared_routes_pct,
    round(sum(c.flights * c.own_pct) / sum(c.flights), 1)                 AS own_on_time_pct,
    round(sum(c.flights * c.others_pct) / sum(c.flights), 1)              AS rivals_on_time_pct,
    round(sum(c.flights * (c.own_pct - c.others_pct)) / sum(c.flights), 1) AS gap_vs_rivals_pts
FROM contested c JOIN totals t USING (airline_group)
GROUP BY c.airline_group, t.all_flights
HAVING sum(c.flights) >= 2000
ORDER BY gap_vs_rivals_pts DESC;
