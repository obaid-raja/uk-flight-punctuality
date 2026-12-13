# Which UK Airports and Airlines Run on Time?

**An analysis in SQL of every flight at 25 UK airports from January 2023 to September 2026, using the Civil Aviation Authority's official punctuality statistics. Is punctuality still improving, and which airports and airlines are most reliable?**

[![tests](https://github.com/obaid-raja/uk-flight-punctuality/actions/workflows/tests.yml/badge.svg)](https://github.com/obaid-raja/uk-flight-punctuality/actions/workflows/tests.yml)
![SQL](https://img.shields.io/badge/SQL-DuckDB-FFF000?logo=duckdb&logoColor=black)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Data](https://img.shields.io/badge/Data-Civil_Aviation_Authority-1d70b8)
![Updated](https://img.shields.io/badge/Data_to-September_2026-555)
![Status](https://img.shields.io/badge/Status-in_progress-E97627)

> **Work in progress.** Done so far: loading and cleaning 45 months of CAA files, reconciling them with the CAA's published totals, and the trend, airport and airline analysis. Next: a like-for-like airline comparison on shared routes, the worst routes, and an interactive app.

## At a glance

| 72.0% | 62.7% → 72.0% | 80.0% vs 61.5% | 990 of 1,123 |
|:---:|:---:|:---:|:---:|
| of flights on time, January to September 2026, the same as 2025 | on-time share over the same months, 2023 to 2026: the recovery has stalled | Liverpool, the most punctual of 23 airports, against Manchester, the least | airport-months where my totals match the CAA's published figures exactly |

## The question

Late flights cost airlines money in compensation and crew time, cost airports their reputation, and spoil passengers' holidays. The CAA publishes punctuality every month for every UK reporting airport, broken down by destination, airline and direction. That is about 7,000 rows a month, in percentages that cannot simply be added up.

I loaded 45 months of these files into a database and am answering the questions in SQL.

## Findings so far

**1. The recovery since 2023 has stalled.** From January to September, the share of flights on time (early to 15 minutes late, the CAA's definition) rose from **62.7% in 2023** to 65.8% in 2024 and **72.0% in 2025**, then stayed at **72.0% in 2026**. Cancellations rose from 1.04% to 1.32%, and flights more than 3 hours late from 0.57% to 0.62%.

![On-time share by month, 2023 to 2026](outputs/figures/1_seasonality.png)

**2. Summer is when it goes wrong, every year.** In 2025 and 2026, February to April ran at about 80% on time, while July and August ranged from 53% to 68% across the four years. In 2026, June and August were worse than in 2025, and July and September better.

**3. Liverpool is the most punctual UK airport, and Manchester the least.** Of the 23 airports with at least 5,000 flights this year, Liverpool had **80.0%** of flights on time and Manchester **61.5%**, down 3.6 points on 2025. Heathrow (76.9%) is the most punctual of the large London airports; Gatwick is at 69.6%. Among the biggest airlines, British Airways (76.0%) leads Ryanair (72.1%) and easyJet (70.2%); next I will test whether that is about the airlines or the routes they fly.

![Airport league table, January to September 2026](outputs/figures/2_airports.png)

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
| [`11_seasonality.sql`](sql/11_seasonality.sql) | Is summer always worse? | `PIVOT` years into columns |

## How I built it

- **Percentages to counts.** The CAA gives each lateness band as a percentage of all flights on a row, including cancelled ones. These are turned into flight counts on load, and every total adds counts before dividing. Averaging percentages would let a route with 5 flights count as much as one with 500 (a test checks this).
- **Reconciled with the CAA.** My airport totals match the CAA's published airport totals exactly in **990 of 1,123 airport-months**, cover **99.94%** of the CAA's flights, and agree on the on-time rate within 0.5 points in 1,119. The CAA's route-level file leaves out a handful of flights that its airport totals include; the checks allow for that but stop the pipeline if the gap grows.
- **Messy source files.** Dates arrive as `202609`, one older file used Windows encoding, airlines file under several company names (easyJet UK, easyJet Europe, easyJet Switzerland), and the files include about 37,000 empty placeholder rows.

**Tools:** SQL (DuckDB), Python, pandas, Matplotlib, pytest, GitHub Actions

<details>
<summary><b>Assumptions and limitations</b></summary>

- **One flight, two airports.** A flight between two UK airports appears at both, as a departure and an arrival, exactly as in the CAA's own statistics.
- **Delay causes are not in the data.** A late flight may be late because of weather, air traffic control, the airport, the airline, or a delay earlier in the day.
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
python run_sql.py --download      # download the CAA files (about 60 MB), then load, check and analyse
python run_sql.py                 # re-run the SQL on files already downloaded
pip install pytest && pytest      # tests: counts not percentages, encoding, CAA reconciliation, every query runs
```

```
sql/              01_load · 02_checks · 03_reconciliation_summary · one question per file
punctuality/      data.py (download, re-encode) · db.py (runs the SQL files) · figures.py
run_sql.py        the pipeline
data/processed/   flights.parquet (the clean table, 254,075 rows)
outputs/          tables/ (one CSV per query, headline numbers) · figures/
tests/
```

</details>

---

Source: UK Civil Aviation Authority, [UK flight punctuality statistics](https://www.caa.co.uk/data-and-analysis/uk-aviation-market/flight-punctuality/uk-flight-punctuality-statistics/), January 2023 to September 2026. Referenced as the CAA requires; the CAA gives no warranty as to the data's accuracy, and it may not be sold on.
Built by **Obaid Ullah Masood Raja** · [LinkedIn](https://www.linkedin.com/in/raja-obaid) · [More projects](https://github.com/obaid-raja)
