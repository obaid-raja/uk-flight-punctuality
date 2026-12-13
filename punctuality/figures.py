"""Static charts for the README, drawn from the SQL results."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

SURFACE, INK, INK2, MUTED, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
BLUE, ORANGE, AQUA, GREY, LIGHT = "#2a78d6", "#eb6834", "#1baf7a", "#a9a79f", "#d6d4cc"
pct = FuncFormatter(lambda v, _: f"{v:.0f}%")


def _ax(h=4.8, w=9.5, title=None, sub=None, grid="y"):
    fig, ax = plt.subplots(figsize=(w, h), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=INK2, labelsize=10, length=0)
    ax.grid(axis=grid, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    if title:
        extra = 13 * sub.count("\n") if sub else 0      # room for a two-line subtitle
        ax.set_title(title, loc="left", fontsize=12.5, fontweight="bold", color=INK, pad=24 + extra)
    if sub:
        ax.text(0, 1.012, sub, transform=ax.transAxes, fontsize=9.5, color=MUTED, va="bottom")
    return fig, ax


def _save(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def _name(a: str) -> str:
    """CAA names are upper case; show them in title case."""
    if not a.isupper():                      # already a brand name such as easyJet
        return a
    t = a.title().replace("(John Lennon)", "").replace("(George Best)", "").replace(" International", "")
    t = t.replace("Cardiff Wales", "Cardiff").replace("Isle Of Man", "Isle of Man").replace(" De ", " de ")
    t = " ".join(w.upper() if w.upper() in {"KLM", "TUI", "SAS", "USA", "UAE", "THY"} else w for w in t.split())
    return t.replace(" Airlines", "").strip()


def seasonality(s: pd.DataFrame, path):
    fig, ax = _ax(title="Summer is when flights run late, every year",
                  sub="Share of flights on time (early to 15 minutes late), by month (%)")
    years = [c for c in s.columns if str(c).isdigit()]
    colours = {years[0]: LIGHT, years[1]: GREY, years[2]: INK2, years[-1]: BLUE}
    for y in years:
        last = y == years[-1]
        d = s[["month_name", y]].dropna()
        ax.plot(d["month_name"], d[y], color=colours.get(y, GREY), linewidth=2.6 if last else 1.6,
                marker="o", markersize=4 if last else 3)
        ax.text(len(d) - 1 + 0.15, d[y].iloc[-1], str(y), color=colours.get(y, GREY), fontsize=10,
                fontweight="bold" if last else "normal", va="center")
    ax.yaxis.set_major_formatter(pct)
    ax.set_xlim(-0.3, 12.2)
    _save(fig, path)


def airports(a: pd.DataFrame, path):
    a = a.sort_values("on_time_pct")
    fig, ax = _ax(h=7.2, title="Liverpool is the UK's most punctual airport; Manchester is the least",
                  sub=f"Share of flights on time, January to September 2026 (%), airports with 5,000+ flights", grid="x")
    names = [_name(x) for x in a["airport"]]
    cols = [ORANGE if n == "Manchester" else BLUE if n == "Liverpool" else GREY for n in names]
    ax.barh(names, a["on_time_pct"], color=cols, height=0.7)
    for i, (v, c) in enumerate(zip(a["on_time_pct"], a["change_pts"])):
        ax.text(v + 0.4, i, f"{v:.1f}%  ({c:+.1f})", va="center", fontsize=9, color=INK2)
    ax.set_xlim(40, max(a["on_time_pct"]) + 9)
    ax.xaxis.set_major_formatter(pct)
    ax.text(1, -0.06, "In brackets: change in points on the same months of 2025", transform=ax.transAxes,
            ha="right", fontsize=8.5, color=MUTED)
    _save(fig, path)


def like_for_like(lf: pd.DataFrame, al: pd.DataFrame, path):
    """Headline on-time rate against the gap to rivals on the same routes, for the biggest airlines."""
    big = al[al["flights"] >= 15000].set_index("airline")
    d = lf.set_index("airline").join(big[["on_time_pct"]].rename(columns={"on_time_pct": "headline"}), how="inner")
    d = d.sort_values("gap_vs_rivals_pts")
    fig, ax = _ax(h=5.4, title="Like for like, easyJet matches its rivals; Jet2 and TUI fall behind",
                  sub="On-time rate compared with other airlines on the same route, airport, direction and month,\n"
                      "January to September 2026 (percentage points)", grid="x")
    names = [_name(x) for x in d.index]
    cols = [ORANGE if v < 0 else BLUE for v in d["gap_vs_rivals_pts"]]
    ax.barh(names, d["gap_vs_rivals_pts"], color=cols, height=0.65)
    ax.axvline(0, color=AXIS, linewidth=1)
    for i, (g, h, s) in enumerate(zip(d["gap_vs_rivals_pts"], d["headline"], d["share_on_shared_routes_pct"])):
        ax.text(max(g, 0) + 0.3, i, f"{g:+.1f}   (headline {h:.1f}% on time; {s:.0f}% of its flights compared)",
                va="center", fontsize=8.8, color=INK2)
    ax.set_xlim(min(-1.5, d["gap_vs_rivals_pts"].min() - 1), d["gap_vs_rivals_pts"].max() + 13)
    _save(fig, path)


def summer_routes(r: pd.DataFrame, path, n=12):
    r = r.head(n).iloc[::-1]
    fig, ax = _ax(h=5.6, title="The worst busy routes of summer 2026 were mostly to Greek islands",
                  sub="Share of flights on time, June to August 2026 (%), routes with 500+ flights", grid="x")
    names = [f"{_name(a)} to {_name(d)}" for a, d in zip(r["airport"], r["destination"])]
    ax.barh(names, r["on_time_pct"], color=[BLUE if c == "GREECE" else GREY for c in r["country"]], height=0.65)
    for i, (v, f) in enumerate(zip(r["on_time_pct"], r["flights"])):
        ax.text(v + 0.6, i, f"{v:.0f}%  ({int(f):,} flights)", va="center", fontsize=9, color=INK2)
    ax.set_xlim(0, r["on_time_pct"].max() + 18)
    ax.xaxis.set_major_formatter(pct)
    ax.text(1, -0.08, "Blue: routes to Greece", transform=ax.transAxes, ha="right", fontsize=8.5, color=BLUE)
    _save(fig, path)


def countries(c: pd.DataFrame, path, n=14):
    c = pd.concat([c.head(n // 2), c.tail(n // 2)]).drop_duplicates().iloc[::-1]
    fig, ax = _ax(h=5.6, title="Flights to Greece, Egypt and Cyprus were the least punctual",
                  sub="Share of flights on time by country flown to or from, January to September 2026 (%),\n"
                      "countries with 10,000+ flights: least and most punctual", grid="x")
    names = [x.title().replace("(Excluding Madeira)", "").replace("Spain(Canary Islands)", "Canary Islands")
             .replace("Usa", "USA").replace("United Kingdom", "UK (domestic)").replace("Irish Republic", "Ireland").strip()
             for x in c["country"]]
    ax.barh(names, c["on_time_pct"], color=[ORANGE if v < 62 else GREY for v in c["on_time_pct"]], height=0.65)
    for i, v in enumerate(c["on_time_pct"]):
        ax.text(v + 0.5, i, f"{v:.1f}%", va="center", fontsize=9, color=INK2)
    ax.set_xlim(40, c["on_time_pct"].max() + 7)
    ax.xaxis.set_major_formatter(pct)
    _save(fig, path)
