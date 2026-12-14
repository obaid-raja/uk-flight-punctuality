"""UK flight punctuality: an interactive app on CAA data. Every number is a SQL query run live with DuckDB."""
import json
from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
PARQUET = (ROOT / "data" / "processed" / "flights.parquet").as_posix()
AIRPORTS_CSV = (ROOT / "data" / "airports.csv").as_posix()
TABLES = ROOT / "outputs" / "tables"
SQL_DIR = ROOT / "sql"

NAVY, BLUE, SKY, GOOD, BAD, AMBER = "#0E1A2B", "#2F6FED", "#9DB9F5", "#12A37F", "#E4572E", "#F2A93B"
INK2, MUTED, GRID = "#4A5568", "#8A94A6", "#E6EAF2"

st.set_page_config(page_title="UK flight punctuality", page_icon="✈️", layout="wide")

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, .stDataFrame, button, input {{ font-family: 'Inter', sans-serif; }}
.block-container {{ padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1280px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
.hero {{ background: linear-gradient(120deg, {NAVY} 0%, #1C3357 55%, #234A86 100%); color: white;
        border-radius: 18px; padding: 30px 34px 26px 34px; margin-bottom: 18px; position: relative; overflow: hidden; }}
.hero:after {{ content: "✈"; position: absolute; right: 34px; top: 8px; font-size: 120px; opacity: .08; transform: rotate(-12deg); }}
.hero .over {{ font-size: 12px; letter-spacing: .14em; text-transform: uppercase; color: {SKY}; font-weight: 600; }}
.hero h1 {{ font-size: 38px; line-height: 1.12; margin: 8px 0 10px 0; font-weight: 800; color: white; }}
.hero p {{ font-size: 16px; color: #D5DEEE; max-width: 860px; margin: 0; }}
.hero .chips {{ margin-top: 16px; }}
.chip {{ display: inline-block; background: rgba(255,255,255,.10); border: 1px solid rgba(255,255,255,.18);
        border-radius: 999px; padding: 4px 12px; font-size: 12.5px; margin: 0 6px 6px 0; color: #E8EEF9; }}
.kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 8px; }}
.kpi {{ background: white; border-radius: 14px; padding: 16px 18px; border: 1px solid {GRID}; min-height: 124px;
       box-shadow: 0 1px 2px rgba(14,26,43,.04); }}
.kpi .label {{ font-size: 13px; color: {INK2}; font-weight: 500; }}
.kpi .value {{ font-size: 30px; font-weight: 800; color: {NAVY}; margin: 4px 0 6px 0; letter-spacing: -.01em; }}
.pill {{ display: inline-block; border-radius: 999px; padding: 2px 10px; font-size: 12px; font-weight: 600; }}
.pill.good {{ background: #E3F6F0; color: #0B7A5E; }} .pill.bad {{ background: #FDEBE6; color: #B23A1B; }}
.pill.neutral {{ background: #EEF2F8; color: {INK2}; }}
.card {{ background: white; border-radius: 14px; padding: 18px 20px; border: 1px solid {GRID}; margin-bottom: 12px; }}
.card h4 {{ margin: 0 0 6px 0; font-size: 15px; color: {NAVY}; }}
.card p {{ margin: 0; font-size: 14px; color: {INK2}; line-height: 1.5; }}
.insight {{ border-left: 4px solid {BLUE}; }} .insight.warn {{ border-left-color: {BAD}; }} .insight.ok {{ border-left-color: {GOOD}; }}
.section {{ font-size: 20px; font-weight: 700; color: {NAVY}; margin: 14px 0 2px 0; }}
.sub {{ font-size: 14px; color: {MUTED}; margin-bottom: 8px; }}
.airline-card {{ background: white; border: 1px solid {GRID}; border-radius: 14px; padding: 14px 16px; height: 100%; }}
.airline-card .name {{ font-weight: 700; color: {NAVY}; font-size: 15px; }}
.airline-card .big {{ font-size: 28px; font-weight: 800; margin: 2px 0; }}
.airline-card .meta {{ font-size: 12.5px; color: {MUTED}; }}
.bar {{ height: 6px; background: {GRID}; border-radius: 6px; margin-top: 8px; }}
.bar > div {{ height: 6px; border-radius: 6px; }}
div[data-testid="stTabs"] button[role="tab"] {{ font-size: 15px; font-weight: 600; padding: 8px 14px; }}
.footer {{ color: {MUTED}; font-size: 12.5px; margin-top: 28px; border-top: 1px solid {GRID}; padding-top: 12px; }}
@media (max-width: 900px) {{ .kpis {{ grid-template-columns: repeat(2, 1fr); }} .hero h1 {{ font-size: 28px; }} }}
</style>
""", unsafe_allow_html=True)


# ---------- data ----------

@st.cache_resource
def con():
    c = duckdb.connect()
    c.execute(f"CREATE VIEW flights AS SELECT * FROM read_parquet('{PARQUET}')")
    c.execute(f"CREATE VIEW airport_ref AS SELECT * FROM read_csv('{AIRPORTS_CSV}')")
    return c


@st.cache_data
def q(sql: str, params: tuple = ()) -> pd.DataFrame:
    return con().execute(sql, list(params)).df()


H = json.loads((TABLES / "headline_numbers.json").read_text(encoding="utf-8"))
# round half up to one decimal (62.65 -> 62.7), matching the README, not banker's rounding
H = {k: (float(f"{v + 1e-9:.1f}") if isinstance(v, float) and k.endswith(("_year", "_latest")) and "cancel" not in k else v)
     for k, v in H.items()}
YEAR = int(H["data_to"][:4])
LAST_MONTH = int(H["data_to"][5:7])
NAMES = q("SELECT airport, name FROM airport_ref").set_index("airport")["name"].to_dict()


def nice(s: str) -> str:
    if s in NAMES:
        return NAMES[s]
    if not s.isupper():
        return s
    t = s.title().replace(" De ", " de ").replace("(", "").replace(")", "")
    return " ".join(w.upper() if w.upper() in {"KLM", "SAS", "USA", "UAE", "THY", "TUI"} else w for w in t.split())


def colour_for(pct, lo=60, hi=80):
    if pct >= hi - 3:
        return GOOD
    if pct <= lo + 3:
        return BAD
    return AMBER


def style(fig, height=380, title=None, ysuffix="%"):
    fig.update_layout(template="plotly_white", height=height, margin=dict(l=8, r=8, t=48 if title else 16, b=8),
                      font=dict(family="Inter, sans-serif", size=13, color=INK2),
                      title=dict(text=title, x=0, font=dict(size=16, color=NAVY)) if title else None,
                      paper_bgcolor="white", plot_bgcolor="white", hoverlabel=dict(font_family="Inter"),
                      legend=dict(orientation="h", y=1.02, x=1, xanchor="right", yanchor="bottom", title=None))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, ticksuffix=ysuffix)
    fig.update_xaxes(showgrid=False)
    return fig


def show_sql(sql: str, label="See the SQL behind this"):
    with st.expander(label):
        st.code(sql.strip(), language="sql")


YTD = f"year(month) = {YEAR}"
YTD_PREV = f"year(month) = {YEAR - 1} AND month(month) <= {LAST_MONTH}"

# ---------- header ----------

st.markdown(f"""
<div class="hero">
  <div class="over">UK flight punctuality · Civil Aviation Authority data to {pd.Timestamp(H['data_to']):%B %Y}</div>
  <h1>Which UK airports and airlines run on time?</h1>
  <p>Every flight at 25 UK airports since January 2023, analysed in SQL. Explore the airports, compare airlines fairly
     on the routes they share, and check any route before you book.</p>
  <div class="chips"><span class="chip">{H['rows']:,} rows</span><span class="chip">45 months</span>
  <span class="chip">25 airports</span><span class="chip">Reconciled with the CAA's own totals</span>
  <span class="chip">Built by Obaid Ullah Masood Raja</span></div>
</div>""", unsafe_allow_html=True)


def pill(delta, good_when_up=True, suffix=" pts"):
    cls = "neutral" if abs(delta) < 0.05 else ("good" if (delta > 0) == good_when_up else "bad")
    arrow = "→" if cls == "neutral" else ("▲" if delta > 0 else "▼")
    return f'<span class="pill {cls}">{arrow} {delta:+.1f}{suffix} on {YEAR - 1}</span>'


best, worst = nice(H["best_airport"]), nice(H["worst_airport"])
st.markdown(f"""
<div class="kpis">
  <div class="kpi"><div class="label">Flights on time, {H['ytd_months']} {YEAR}</div>
    <div class="value">{H['on_time_latest']:.1f}%</div>{pill(H['on_time_latest'] - H['on_time_prev_year'])}</div>
  <div class="kpi"><div class="label">Flights cancelled</div>
    <div class="value">{H['cancel_latest']:.2f}%</div>{pill(H['cancel_latest'] - H['cancel_prev_year'], False)}</div>
  <div class="kpi"><div class="label">Most punctual airport</div>
    <div class="value">{best}</div><span class="pill good">{H['best_airport_pct']:.1f}% on time</span></div>
  <div class="kpi"><div class="label">Least punctual airport</div>
    <div class="value">{worst}</div><span class="pill bad">{H['worst_airport_pct']:.1f}% on time</span></div>
</div>""", unsafe_allow_html=True)

tab_over, tab_airport, tab_airline, tab_route, tab_sql = st.tabs(
    ["Overview", "Airport profile", "Airlines, fairly compared", "Route finder", "The SQL"])

# ---------- overview ----------

with tab_over:
    left, right = st.columns([1.7, 1], gap="large")
    map_sql = f"""
SELECT r.name, r.lat, r.lon,
       sum(f.flights)                                AS flights,
       round(100.0 * sum(f.on_time) / sum(f.flights), 1) AS on_time_pct,
       round(sum(f.delay_minutes) / sum(f.matched), 1)   AS avg_delay
FROM flights f JOIN airport_ref r USING (airport)
WHERE {YTD}
GROUP BY ALL
ORDER BY flights DESC"""
    m = q(map_sql)
    with left:
        st.markdown(f'<div class="section">Punctuality by airport, {H["ytd_months"]} {YEAR}</div>'
                    '<div class="sub">Bubble size: flights. Colour: share on time (early to 15 minutes late).</div>',
                    unsafe_allow_html=True)
        fig = px.scatter_map(m, lat="lat", lon="lon", size="flights", color="on_time_pct", hover_name="name",
                             hover_data={"flights": ":,", "on_time_pct": ":.1f", "avg_delay": ":.1f", "lat": False, "lon": False},
                             color_continuous_scale=[[0, BAD], [0.5, AMBER], [1, GOOD]], range_color=[60, 80],
                             size_max=46, zoom=4.55, center={"lat": 54.3, "lon": -2.6}, map_style="carto-positron",
                             labels={"on_time_pct": "On time %", "flights": "Flights", "avg_delay": "Avg delay (min)"})
        fig.update_layout(height=560, margin=dict(l=0, r=0, t=0, b=0),
                          coloraxis_colorbar=dict(title="On time", ticksuffix="%", len=0.45, thickness=12,
                                                  x=0.97, xanchor="right", y=0.95, yanchor="top",
                                                  bgcolor="rgba(255,255,255,.85)", outlinewidth=0))
        st.plotly_chart(fig, width="stretch", config={"scrollZoom": False})
        show_sql(map_sql)
    with right:
        st.markdown('<div class="section">What stands out</div><div class="sub">From the SQL analysis in this project</div>',
                    unsafe_allow_html=True)
        st.markdown(f"""
<div class="card insight warn"><h4>The recovery has stalled</h4><p>{H['on_time_first_year']:.1f}% of flights were on time
in the first nine months of 2023 and {H['on_time_prev_year']:.1f}% in 2025. In 2026 it is {H['on_time_latest']:.1f}%:
no better, and cancellations are up from {H['cancel_prev_year']:.2f}% to {H['cancel_latest']:.2f}%.</p></div>
<div class="card insight ok"><h4>{best} beats {worst} by {H['best_airport_pct'] - H['worst_airport_pct']:.0f} points</h4>
<p>The two airports are 30 miles apart. {worst} is last of {H['airports_ranked']} airports and fell
{abs(H['worst_airport_change']):.1f} points this year.</p></div>
<div class="card insight"><h4>League tables flatter some airlines</h4><p>easyJet ranks below Ryanair and British Airways,
but on the same routes it is level with its rivals ({H['easyjet_gap']:+.1f} points). Ryanair beats rivals on shared routes
by {H['ryanair_gap']:.1f} points. See <b>Airlines, fairly compared</b>.</p></div>
<div class="card insight warn"><h4>Summer holiday routes are the worst bets</h4><p>{H['summer_routes_under_50']} busy
routes had fewer than half their flights on time this summer. {H['worst_route']}: {H['worst_route_pct']:.0f}%.</p></div>
""", unsafe_allow_html=True)

    st.markdown('<div class="section">Every summer, punctuality drops</div>'
                '<div class="sub">Share of flights on time by month. 2026 in blue.</div>', unsafe_allow_html=True)
    season_sql = """
SELECT year(month) AS year, month(month) AS m, strftime(month, '%b') AS month_name,
       100.0 * sum(on_time) / sum(flights) AS on_time_pct
FROM flights
GROUP BY ALL
ORDER BY year, m"""
    s = q(season_sql)
    fig = go.Figure()
    shades = {YEAR - 3: "#D9DEE8", YEAR - 2: "#B7C0D0", YEAR - 1: "#7D8AA3", YEAR: BLUE}
    for y, d in s.groupby("year"):
        fig.add_scatter(x=d["month_name"], y=d["on_time_pct"], name=str(y), mode="lines+markers",
                        line=dict(color=shades.get(y, GRID), width=4 if y == YEAR else 2),
                        marker=dict(size=7 if y == YEAR else 5), hovertemplate=f"{y} %{{x}}: %{{y:.1f}}%<extra></extra>")
    fig.add_vrect(x0="Jun", x1="Aug", fillcolor=AMBER, opacity=0.08, line_width=0,
                  annotation_text="Summer peak", annotation_position="top left", annotation_font_color=INK2)
    st.plotly_chart(style(fig, 360), width="stretch")
    show_sql(season_sql)

# ---------- airport profile ----------

with tab_airport:
    order = q(f"SELECT airport FROM flights WHERE {YTD} GROUP BY 1 ORDER BY sum(flights) DESC")["airport"].tolist()
    pick = st.selectbox("Choose an airport", order, index=order.index("LIVERPOOL (JOHN LENNON)"), format_func=nice)
    league_sql = f"""
WITH this AS (
    SELECT airport, sum(flights) AS flights,
           100.0 * sum(on_time) / sum(flights)        AS on_time_pct,
           sum(delay_minutes) / sum(matched)          AS avg_delay,
           100.0 * sum(cancelled) / sum(flights)      AS cancelled_pct
    FROM flights WHERE {YTD} GROUP BY airport HAVING sum(flights) >= 5000
),
prev AS (
    SELECT airport, 100.0 * sum(on_time) / sum(flights) AS prev_pct
    FROM flights WHERE {YTD_PREV} GROUP BY airport
)
SELECT this.*, this.on_time_pct - prev.prev_pct AS change_pts,
       RANK() OVER (ORDER BY this.on_time_pct DESC) AS rank
FROM this LEFT JOIN prev USING (airport)
ORDER BY rank"""
    lg = q(league_sql)
    row = lg[lg["airport"] == pick]
    if row.empty:
        st.info(f"{nice(pick)} had fewer than 5,000 flights this year, so it is not ranked. Its figures are below.")
    else:
        r = row.iloc[0]
        c = st.columns(4)
        cards = [("Rank this year", f"{int(r['rank'])} of {len(lg)}", ""),
                 ("Flights on time", f"{r['on_time_pct']:.1f}%", pill(r["change_pts"])),
                 ("Average delay", f"{r['avg_delay']:.1f} min", ""),
                 ("Flights cancelled", f"{r['cancelled_pct']:.2f}%", "")]
        for col, (label, val, extra) in zip(c, cards):
            col.markdown(f'<div class="kpi"><div class="label">{label}</div><div class="value">{val}</div>{extra}</div>',
                         unsafe_allow_html=True)

    a, b = st.columns([1.35, 1], gap="large")
    trend_sql = """
SELECT month,
       100.0 * sum(on_time) FILTER (WHERE airport = ?) / sum(flights) FILTER (WHERE airport = ?) AS airport_pct,
       100.0 * sum(on_time) / sum(flights)                                                    AS uk_pct
FROM flights GROUP BY month ORDER BY month"""
    t = q(trend_sql, (pick, pick))
    with a:
        fig = go.Figure()
        fig.add_scatter(x=t["month"], y=t["uk_pct"], name="All UK airports", line=dict(color="#B7C0D0", width=2),
                        hovertemplate="%{y:.1f}%")
        fig.add_scatter(x=t["month"], y=t["airport_pct"], name=nice(pick), line=dict(color=BLUE, width=3),
                        fill="tonexty", fillcolor="rgba(47,111,237,.07)", hovertemplate="%{y:.1f}%")
        fig.update_layout(hovermode="x unified")
        st.plotly_chart(style(fig, 360, f"{nice(pick)} against all UK airports, month by month"), width="stretch")
        show_sql(trend_sql)
    with b:
        lg2 = lg.sort_values("on_time_pct")
        cols = [BLUE if x == pick else "#CBD3E1" for x in lg2["airport"]]
        fig = go.Figure(go.Bar(x=lg2["on_time_pct"], y=[nice(x) for x in lg2["airport"]], orientation="h",
                               marker_color=cols, text=[f"{v:.1f}%" for v in lg2["on_time_pct"]], textposition="outside",
                               hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
        fig.update_xaxes(range=[50, 88], ticksuffix="%", showgrid=True, gridcolor=GRID)
        fig.update_yaxes(ticksuffix="")
        st.plotly_chart(style(fig, 560, f"League table, {H['ytd_months']} {YEAR}", ysuffix=""), width="stretch")
        show_sql(league_sql)

    x, y = st.columns(2, gap="large")
    airline_sql = f"""
SELECT airline_group AS airline, sum(flights) AS flights,
       round(100.0 * sum(on_time) / sum(flights), 1) AS on_time_pct,
       round(sum(delay_minutes) / nullif(sum(matched), 0), 1) AS avg_delay_min
FROM flights WHERE airport = ? AND {YTD}
GROUP BY airline_group HAVING sum(flights) >= 300
ORDER BY flights DESC LIMIT 10"""
    routes_sql = f"""
SELECT destination, sum(flights) AS flights,
       round(100.0 * sum(on_time) / sum(flights), 1) AS on_time_pct
FROM flights WHERE airport = ? AND {YTD}
GROUP BY destination HAVING sum(flights) >= 300
ORDER BY on_time_pct LIMIT 8"""
    colcfg = {"on_time_pct": st.column_config.ProgressColumn("On time", format="%.1f%%", min_value=0, max_value=100),
              "flights": st.column_config.NumberColumn("Flights", format="%d"),
              "avg_delay_min": st.column_config.NumberColumn("Avg delay (min)", format="%.1f")}
    with x:
        st.markdown(f'<div class="section">Biggest airlines at {nice(pick)}</div>', unsafe_allow_html=True)
        d = q(airline_sql, (pick,))
        d["airline"] = d["airline"].map(nice)
        st.dataframe(d, hide_index=True, width="stretch", column_config=colcfg)
    with y:
        st.markdown(f'<div class="section">Least punctual routes from {nice(pick)}</div>', unsafe_allow_html=True)
        d = q(routes_sql, (pick,))
        d["destination"] = d["destination"].map(nice)
        st.dataframe(d, hide_index=True, width="stretch", column_config=colcfg)

# ---------- airlines ----------

with tab_airline:
    lf = pd.read_csv(TABLES / "like_for_like.csv")
    al = pd.read_csv(TABLES / "airlines.csv")
    big = al[al["flights"] >= 15000][["airline", "on_time_pct"]].rename(columns={"on_time_pct": "headline"})
    d = lf.merge(big, on="airline").sort_values("gap_vs_rivals_pts")
    st.markdown('<div class="section">Is an airline punctual, or does it just fly easy routes?</div>'
                '<div class="sub">Each airline is compared only with the other airlines flying the same route, from the same '
                'UK airport, in the same direction and month. Grey: its rivals on those routes. Coloured: the airline.</div>',
                unsafe_allow_html=True)
    fig = go.Figure()
    for _, r in d.iterrows():
        colr = GOOD if r["gap_vs_rivals_pts"] > 0.5 else BAD if r["gap_vs_rivals_pts"] < -0.5 else AMBER
        fig.add_scatter(x=[r["rivals_on_time_pct"], r["own_on_time_pct"]], y=[nice(r["airline"])] * 2, mode="lines",
                        line=dict(color=colr, width=3), showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=d["rivals_on_time_pct"], y=[nice(a) for a in d["airline"]], mode="markers", name="Rivals on the same routes",
                    marker=dict(color="#B7C0D0", size=13), hovertemplate="Rivals: %{x:.1f}%<extra></extra>")
    fig.add_scatter(x=d["own_on_time_pct"], y=[nice(a) for a in d["airline"]], mode="markers+text", name="The airline",
                    marker=dict(color=[GOOD if g > 0.5 else BAD if g < -0.5 else AMBER for g in d["gap_vs_rivals_pts"]], size=15),
                    text=[f"{g:+.1f}" for g in d["gap_vs_rivals_pts"]],
                    textposition=["middle left" if g < 0 else "middle right" for g in d["gap_vs_rivals_pts"]],
                    textfont=dict(color=NAVY, size=12), hovertemplate="Airline: %{x:.1f}%<extra></extra>")
    fig.update_xaxes(ticksuffix="%", showgrid=True, gridcolor=GRID)
    fig.update_yaxes(ticksuffix="")
    st.plotly_chart(style(fig, 520, ysuffix=""), width="stretch")

    c1, c2, c3 = st.columns(3)
    for col, (name, key) in zip([c1, c2, c3], [("easyJet", "easyjet"), ("Ryanair", "ryanair"), ("British Airways", "ba")]):
        g = H[f"{key}_gap"]
        verdict = "level with its rivals" if abs(g) < 0.5 else ("ahead of its rivals" if g > 0 else "behind its rivals")
        col.markdown(f'<div class="card"><h4>{name}</h4><p>Headline: <b>{H[key + "_pct"]:.1f}%</b> on time. On shared routes it is '
                     f'<b>{verdict}</b> ({g:+.1f} points), across {H[key + "_shared"]:.0f}% of its flights.</p></div>',
                     unsafe_allow_html=True)
    show_sql((SQL_DIR / "08_like_for_like.sql").read_text(encoding="utf-8"), "See the SQL: like-for-like comparison")
    st.markdown('<div class="section">Headline league table</div>'
                f'<div class="sub">{H["ytd_months"]} {YEAR}, airlines with 5,000+ flights at UK airports</div>', unsafe_allow_html=True)
    al["airline"] = al["airline"].map(nice)
    st.dataframe(al.drop(columns=["rank"]), hide_index=True, width="stretch", column_config={
        "on_time_pct": st.column_config.ProgressColumn("On time", format="%.1f%%", min_value=0, max_value=100),
        "change_pts": st.column_config.NumberColumn("Change (pts)", format="%+.1f"),
        "flights": st.column_config.NumberColumn("Flights", format="%d"),
        "avg_delay_mins": st.column_config.NumberColumn("Avg delay (min)", format="%.1f"),
        "cancelled_pct": st.column_config.NumberColumn("Cancelled %", format="%.2f"),
        "over_3h_late_per_1000": st.column_config.NumberColumn("3h+ late per 1,000", format="%.1f")})

# ---------- route finder ----------

with tab_route:
    st.markdown('<div class="section">Check a route before you book</div>'
                f'<div class="sub">Flights between a UK airport and a destination, {YEAR} so far, by airline.</div>',
                unsafe_allow_html=True)
    a, b = st.columns(2)
    ap = a.selectbox("UK airport", order, index=order.index("MANCHESTER"), format_func=nice, key="rf_ap")
    dests = q(f"SELECT destination FROM flights WHERE airport = ? AND {YTD} GROUP BY 1 HAVING sum(flights) >= 20 "
              "ORDER BY sum(flights) DESC", (ap,))["destination"].tolist()
    dest = b.selectbox("To or from", dests, index=dests.index("PALMA DE MALLORCA") if "PALMA DE MALLORCA" in dests else 0,
                       format_func=nice)
    route_sql = f"""
SELECT airline_group AS airline,
       sum(flights)                                          AS flights,
       round(100.0 * sum(on_time) / sum(flights), 1)         AS on_time_pct,
       round(sum(delay_minutes) / nullif(sum(matched), 0), 1) AS avg_delay_min,
       round(100.0 * sum(late_61_180 + late_over_180) / sum(flights), 1) AS over_1h_late_pct
FROM flights
WHERE airport = ? AND destination = ? AND {YTD}
GROUP BY airline_group
ORDER BY flights DESC"""
    rd = q(route_sql, (ap, dest))
    tot = q(f"SELECT 100.0 * sum(on_time) / sum(flights) AS p, sum(flights) AS f FROM flights "
            f"WHERE airport = ? AND destination = ? AND {YTD}", (ap, dest)).iloc[0]
    st.markdown(f"**{nice(ap)} and {nice(dest)}:** {int(tot['f']):,} flights this year, **{tot['p']:.1f}%** on time.")
    cols = st.columns(min(4, max(1, len(rd))))
    for i, (_, r) in enumerate(rd.head(4).iterrows()):
        colr = colour_for(r["on_time_pct"])
        cols[i].markdown(f"""<div class="airline-card"><div class="name">{nice(r['airline'])}</div>
<div class="big" style="color:{colr}">{r['on_time_pct']:.0f}%</div><div class="meta">on time · {int(r['flights']):,} flights ·
avg delay {r['avg_delay_min']:.0f} min · {r['over_1h_late_pct']:.0f}% over an hour late</div>
<div class="bar"><div style="width:{r['on_time_pct']:.0f}%; background:{colr}"></div></div></div>""", unsafe_allow_html=True)
    month_sql = """
SELECT month, sum(flights) AS flights, 100.0 * sum(on_time) / sum(flights) AS on_time_pct
FROM flights WHERE airport = ? AND destination = ?
GROUP BY month ORDER BY month"""
    md = q(month_sql, (ap, dest))
    fig = go.Figure(go.Bar(x=md["month"], y=md["on_time_pct"], customdata=md["flights"],
                           marker_color=[colour_for(v) for v in md["on_time_pct"]],
                           hovertemplate="%{x|%b %Y}: %{y:.1f}% on time, %{customdata:,} flights<extra></extra>"))
    st.plotly_chart(style(fig, 330, "On time by month since 2023"), width="stretch")
    show_sql(route_sql)

# ---------- SQL ----------

with tab_sql:
    st.markdown('<div class="section">All the analysis is SQL</div>'
                '<div class="sub">Run in order by run_sql.py on a DuckDB database. The pipeline stops if the checks in 02 fail.</div>',
                unsafe_allow_html=True)
    rec = H
    st.markdown(f"""<div class="card insight ok"><h4>Reconciled with the CAA's published totals</h4><p>
{rec['exact_flight_count']} of {rec['airport_months']} airport-months match the CAA's flight count exactly; my totals are
{rec['my_share_of_caa_flights_pct']}% of the CAA's flights; on-time rates agree within 0.5 points in
{rec['on_time_within_half_point']} airport-months.</p></div>""", unsafe_allow_html=True)
    for f in sorted(SQL_DIR.glob("*.sql")):
        text = f.read_text(encoding="utf-8")
        first = next((l[3:] for l in text.splitlines()[1:] if l.startswith("-- ") and l[3:].strip()), "")
        with st.expander(f"{f.name}  ·  {first}"):
            st.code(text, language="sql")

st.markdown(f"""<div class="footer">Source: UK Civil Aviation Authority, UK flight punctuality statistics,
January 2023 to {pd.Timestamp(H['data_to']):%B %Y}. On time means early to 15 minutes late, the CAA's definition, as a share of
all planned flights including cancellations. A flight between two UK airports counts at both. Code:
<a href="https://github.com/obaid-raja/uk-flight-punctuality">github.com/obaid-raja/uk-flight-punctuality</a></div>""",
            unsafe_allow_html=True)
