# Which UK Airports and Airlines Run on Time?

**An analysis in SQL of every flight at 25 UK airports from January 2023 to September 2026, using the Civil Aviation Authority's official punctuality statistics. Is punctuality still improving, which airports and airlines are best, and is an airline's ranking about how well it runs or just about where it flies?**

[![Live app](https://img.shields.io/badge/Live_app-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](#)
[![tests](https://github.com/obaid-raja/uk-flight-punctuality/actions/workflows/tests.yml/badge.svg)](https://github.com/obaid-raja/uk-flight-punctuality/actions/workflows/tests.yml)
![SQL](https://img.shields.io/badge/SQL-DuckDB-FFF000?logo=duckdb&logoColor=black)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Data](https://img.shields.io/badge/Data-Civil_Aviation_Authority-1d70b8)
![Updated](https://img.shields.io/badge/Data_to-September_2026-555)

[![The app: punctuality at UK airports, with the SQL behind every chart](docs/app.png)](#)

<sub>The Streamlit app: a map of every UK airport coloured by punctuality, airport profiles, airlines compared fairly on shared routes, and a route finder for any UK airport and destination. Every chart runs its SQL live and shows the query. *Live link added after deployment.*</sub>

## At a glance

| 72.0% | 80.0% vs 61.5% | −0.2 pts | 32% |
|:---:|:---:|:---:|:---:|
| of flights on time, January to September 2026: no better than 2025 (72.0%), up from 62.7% in 2023 | Liverpool, the most punctual of 23 airports, against Manchester, the least | easyJet's on-time gap to rival airlines on the same routes: its low ranking is mostly about where it flies | of Manchester to Rhodes flights on time in summer 2026, the worst busy route |

## The question

Late flights cost airlines money in compensation and crew time, cost airports their reputation, and spoil passengers' holidays. The CAA publishes punctuality every month for every UK reporting airport, broken down by destination, airline and direction. That is about 7,000 rows a month, in percentages that cannot simply be added up.

I loaded 45 months of these files into a database and answered the questions in SQL: is punctuality still improving, which airports and airlines are most reliable, and how much of an airline's league position is down to the routes and airports it flies from.

## Key findings

**1. The recovery since 2023 has stalled.** From January to September, the share of flights on time (early to 15 minutes late, the CAA's definition) rose from **62.7% in 2023** to 65.8% in 2024 and **72.0% in 2025**, then stayed at **72.0% in 2026**. Cancellations rose from 1.04% to 1.32%, and flights more than 3 hours late from 0.57% to 0.62%.

![On-time share by month, 2023 to 2026](outputs/figures/1_seasonality.png)

**2. Summer is when it goes wrong, every year.** In 2025 and 2026, February to April ran at about 80% on time, while July and August ranged from 53% to 68% across the four years. In 2026, June and August were worse than in 2025, and July and September better.

**3. Liverpool is the most punctual UK airport, and Manchester the least.** Of the 23 airports with at least 5,000 flights this year, Liverpool had **80.0%** of flights on time and Manchester **61.5%**, down 3.6 points on 2025. Heathrow (76.9%) is the most punctual of the large London airports; Gatwick is at 69.6%.

![Airport league table, January to September 2026](outputs/figures/2_airports.png)

**4. On the same routes, easyJet is as punctual as its rivals.** In the headline table, easyJet (70.2%) trails Ryanair (72.1%) and British Airways (76.0%). But comparing each airline only with the other airlines flying **the same route, from the same airport, in the same direction and month**, easyJet is level with its rivals (**−0.2 points**, across 54% of its flights). Ryanair beats its rivals by 2.1 points and British Airways by 0.7. Holiday airlines Jet2 (−2.9) and TUI (−3.8) fall behind even on shared routes.

![Each airline against its rivals on the same routes](outputs/figures/3_like_for_like.png)

**5. The worst busy routes were to Greek islands.** Of 334 routes with at least 500 flights in June to August 2026, 34 had fewer than half of their flights on time. Manchester to Rhodes was the worst at **32%**. Across the year so far, flights to and from Greece were on time only 56.8% of the time, against 77.0% for UK domestic flights.

![Worst busy routes, summer 2026](outputs/figures/4_summer_routes.png)

![On-time share by country](outputs/figures/5_countries.png)

## What this means

- **For passengers:** the airport and the route matter more than the airline. This year, a flight at Liverpool was on time 80% of the time, against 62% at Manchester, only 30 miles away.
- **For airlines:** headline league tables reward easy networks. Judging an airline fairly means comparing it on shared routes, as here.
- **For Manchester Airport:** it ranks last, it fell further this year, and its summer holiday routes dominate the worst-routes list. Fixing summer operations there would move the national figure.

## The SQL

All analysis is in [`sql/`](sql/), run in order by [`run_sql.py`](run_sql.py) on a DuckDB database. Python only runs the files, saves the results and draws the charts.

| File | Question | SQL used |
|---|---|---|
| [`01_load.sql`](sql/01_load.sql) | Load 45 monthly files into one clean table | `read_csv` over a file pattern, explicit casts, `CASE` to group airline brands, percentages converted to counts |
| [`02_checks.sql`](sql/02_checks.sql) | Do my totals match the CAA's own airport totals? | `FULL JOIN`, `UNION ALL` of checks, `FILTER`; the pipeline stops if any check fails |
| [`04_uk_monthly.sql`](sql/04_uk_monthly.sql) | Month by month, better or worse than last year? | `LAG(..., 12)`, rolling 12-month window (`ROWS BETWEEN 11 PRECEDING`) |
| [`05_year_to_date.sql`](sql/05_year_to_date.sql) | Same months, year against year | cross join to the latest month, `GROUP BY` year |
| [`06_airports.sql`](sql/06_airports.sql) | Airport league table and movers | CTEs, conditional aggregation with `FILTER`, `RANK()` this year and last |
| [`07_airlines.sql`](sql/07_airlines.sql) | Airline league table | `FILTER`, `HAVING`, `RANK()` |
| [`08_like_for_like.sql`](sql/08_like_for_like.sql) | Each airline against its rivals on the same routes | window `SUM() OVER (PARTITION BY ...)` minus the airline's own flights, weighted averages |
| [`09_summer_routes.sql`](sql/09_summer_routes.sql) | Worst busy routes of the summer | `HAVING`, `RANK()` |
| [`10_worst_route_per_airport.sql`](sql/10_worst_route_per_airport.sql) | Each airport's worst route | `ROW_NUMBER()` with `QUALIFY` |
| [`11_seasonality.sql`](sql/11_seasonality.sql) | Is summer always worse? | `PIVOT` years into columns |
| [`12_countries.sql`](sql/12_countries.sql) | Which countries' flights are least punctual? | aggregation and `HAVING` |

The like-for-like comparison is the heart of the project:

```sql
WITH cells AS (            -- one row per airline per route, airport, direction and month
    SELECT month, airport, destination, direction, airline_group,
           sum(flights) AS flights, sum(on_time) AS on_time
    FROM flights
    WHERE year(month) = 2026
    GROUP BY ALL
),
with_route AS (            -- everyone else on the same route = the route total minus this airline
    SELECT *,
           sum(flights) OVER route - flights AS others_flights,
           sum(on_time) OVER route - on_time AS others_on_time
    FROM cells
    WINDOW route AS (PARTITION BY month, airport, destination, direction)
)
SELECT airline_group,
       sum(flights * (100.0 * on_time / flights - 100.0 * others_on_time / others_flights))
         / sum(flights) AS gap_vs_rivals_pts
FROM with_route
WHERE flights >= 5 AND others_flights >= 5    -- only routes where both sides have enough flights
GROUP BY airline_group;
```

## How I built it

```mermaid
flowchart LR
    A[CAA website:<br/>45 monthly route files<br/>and 45 summary files] --> B[Download and<br/>re-encode as UTF-8]
    B --> C[01_load.sql:<br/>one clean table,<br/>percentages to counts]
    C --> D{02_checks.sql:<br/>reconcile with<br/>CAA airport totals}
    D --> E[04 to 12:<br/>one question per file]
    E --> F[Tables, charts,<br/>Parquet file]
    F --> G[Streamlit app running<br/>live SQL in DuckDB]
```

- **Percentages to counts.** The CAA gives each lateness band as a percentage of all flights on a row, including cancelled ones. These are turned into flight counts on load, and every total adds counts before dividing. Averaging percentages would let a route with 5 flights count as much as one with 500 (a test checks this).
- **Reconciled with the CAA.** My airport totals match the CAA's published airport totals exactly in **990 of 1,123 airport-months**, cover **99.94%** of the CAA's flights, and agree on the on-time rate within 0.5 points in 1,119. The CAA's route-level file leaves out a handful of flights that its airport totals include; the checks allow for that but stop the pipeline if the gap grows.
- **Messy source files.** Dates arrive as `202609`, one older file used Windows encoding, airlines file under several company names (easyJet UK, easyJet Europe, easyJet Switzerland), and the files include about 37,000 empty placeholder rows.

**Tools:** SQL (DuckDB), Python, pandas, Matplotlib, Plotly, Streamlit, pytest, GitHub Actions

<details>
<summary><b>Assumptions and limitations</b></summary>

- **One flight, two airports.** A flight between two UK airports appears at both, as a departure and an arrival, exactly as in the CAA's own statistics.
- **Delay causes are not in the data.** A late flight may be late because of weather, air traffic control, the airport, the airline, or a delay earlier in the day. The like-for-like comparison controls for route, airport and month, not for time of day.
- **Like-for-like coverage.** Only routes where an airline and its rivals both have at least 5 flights in a month are compared. Loganair's large lead is based on just 11% of its flights.
- **Method.** The CAA says it introduced a new method for calculating punctuality, without saying when. Each CAA file also repeats the figure for the same month a year earlier, and those repeated figures match what was originally published (0.005 points apart on average in the 2024 files). So year-on-year comparisons here are on the same basis the CAA itself uses.
- **Runway times.** The CAA measures when aircraft reach the runway and converts to gate times with average taxi times, so individual flights may differ.
- **Coverage.** 25 UK airports report; Doncaster Sheffield closed in 2022 and has no flights in the data.

</details>

<details>
<summary><b>Run it yourself</b></summary>

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py              # the app, from data/processed/flights.parquet
python run_sql.py --download      # download the CAA files (about 60 MB), then load, check and analyse
python run_sql.py                 # re-run the SQL on files already downloaded
pip install pytest && pytest      # 6 tests: counts not percentages, like-for-like logic, encoding, CAA reconciliation, every query runs, app runs
```

```
sql/              01_load · 02_checks · 03_reconciliation_summary · 04 to 12: one question each
punctuality/      data.py (download, re-encode) · db.py (runs the SQL files) · figures.py
run_sql.py        the pipeline
app.py            Streamlit app (live SQL on the Parquet file)
data/processed/   flights.parquet (the clean table, 254,075 rows)
outputs/          tables/ (one CSV per query, headline numbers) · figures/
tests/
```

</details>

## Why I built this

I worked on flight demand at Airblue, and almost every analyst job asks for SQL. I wanted a project where the SQL does real work: cleaning messy official files, reconciling them with published totals, and answering a question that a simple league table gets wrong.

---

Source: UK Civil Aviation Authority, [UK flight punctuality statistics](https://www.caa.co.uk/data-and-analysis/uk-aviation-market/flight-punctuality/uk-flight-punctuality-statistics/), January 2023 to September 2026. Referenced as the CAA requires; the CAA gives no warranty as to the data's accuracy, and it may not be sold on.
Built by **Obaid Ullah Masood Raja** · [LinkedIn](https://www.linkedin.com/in/raja-obaid) · [More projects](https://github.com/obaid-raja)
