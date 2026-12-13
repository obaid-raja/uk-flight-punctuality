-- 01_load.sql
-- Load every monthly CAA punctuality file into one clean table: flights.
--
-- One row in the raw files = one month x reporting airport x destination x airline x direction
-- (arrival or departure) x service (scheduled or charter).
--
-- The CAA gives the share of flights in each lateness band as a PERCENTAGE of ALL flights on that row:
-- matched (operated and matched to the schedule) + unmatched + cancelled. The bands plus the unmatched
-- and cancelled shares add up to exactly 100 (checked in 02_checks.sql).
-- Percentages cannot be added up or averaged across rows, so they are turned into FLIGHT COUNTS here.
-- Every later query adds up counts first and only then divides.

CREATE OR REPLACE TABLE raw_flights AS
SELECT *
FROM read_csv('data/raw/*_arr_dep.csv', header = true, union_by_name = true, filename = true,
              all_varchar = true);      -- read everything as text; types are set explicitly below

CREATE OR REPLACE TABLE flights AS
WITH typed AS (
    SELECT
        strptime(reporting_period, '%Y%m')::DATE                              AS month,
        trim(reporting_airport)                                                AS airport,
        trim(origin_destination_country)                                       AS country,
        trim(origin_destination)                                               AS destination,
        trim(airline_name)                                                     AS airline,
        CASE arrival_departure WHEN 'A' THEN 'Arrival' ELSE 'Departure' END    AS direction,
        CASE scheduled_charter WHEN 'S' THEN 'Scheduled' ELSE 'Charter' END    AS service,
        number_flights_matched::INTEGER                                        AS matched,
        actual_flights_unmatched::INTEGER                                      AS unmatched,
        number_flights_cancelled::INTEGER                                      AS cancelled,
        flights_more_than_15_minutes_early_percent::DOUBLE
          + flights_15_minutes_early_to_1_minute_early_percent::DOUBLE
          + flights_0_to_15_minutes_late_percent::DOUBLE                       AS pct_on_time,
        flights_between_16_and_30_minutes_late_percent::DOUBLE
          + flights_between_31_and_60_minutes_late_percent::DOUBLE             AS pct_16_60,
        flights_between_61_and_120_minutes_late_percent::DOUBLE
          + flights_between_121_and_180_minutes_late_percent::DOUBLE           AS pct_61_180,
        flights_between_181_and_360_minutes_late_percent::DOUBLE
          + flights_more_than_360_minutes_late_percent::DOUBLE                 AS pct_over_180,
        flights_unmatched_percent::DOUBLE                                      AS pct_unmatched,
        flights_cancelled_percent::DOUBLE                                      AS pct_cancelled,
        average_delay_mins::DOUBLE                                             AS avg_delay_mins
    FROM raw_flights
)
SELECT
    month, airport, country, destination, airline,
    -- one airline often files under several company names (easyJet UK and easyJet Europe, for example)
    CASE
        WHEN airline LIKE 'EASYJET%'                                    THEN 'easyJet'
        WHEN airline LIKE 'RYANAIR%'                                    THEN 'Ryanair'
        WHEN airline LIKE 'BRITISH AIRWAYS%' OR airline LIKE 'BA CITYFLYER%'
             OR airline LIKE 'BA EUROFLYER%'                            THEN 'British Airways'
        WHEN airline LIKE 'WIZZ AIR%'                                   THEN 'Wizz Air'
        WHEN airline LIKE 'JET2%'                                       THEN 'Jet2'
        WHEN airline LIKE 'TUI%'                                        THEN 'TUI Airways'
        WHEN airline LIKE 'AER LINGUS%'                                 THEN 'Aer Lingus'
        WHEN airline LIKE 'EMERALD AIRLINES%'                           THEN 'Emerald Airlines'
        WHEN airline LIKE 'VIRGIN ATLANTIC%'                            THEN 'Virgin Atlantic'
        WHEN airline LIKE 'LOGANAIR%'                                   THEN 'Loganair'
        ELSE airline
    END                                                                 AS airline_group,
    direction, service,
    matched, unmatched, cancelled,
    matched + unmatched + cancelled                                     AS flights,   -- the base for every percentage
    round((matched + unmatched + cancelled) * pct_on_time  / 100)       AS on_time,   -- CAA definition: early to 15 min late
    round((matched + unmatched + cancelled) * pct_16_60    / 100)       AS late_16_60,
    round((matched + unmatched + cancelled) * pct_61_180   / 100)       AS late_61_180,
    round((matched + unmatched + cancelled) * pct_over_180 / 100)       AS late_over_180,
    matched * avg_delay_mins                                            AS delay_minutes, -- total minutes, so it can be summed
    pct_on_time + pct_16_60 + pct_61_180 + pct_over_180 + pct_unmatched + pct_cancelled AS pct_total
FROM typed
WHERE matched + unmatched + cancelled > 0;     -- the files also hold empty placeholder rows
