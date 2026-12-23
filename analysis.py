"""Three questions about baseball, answered from the Lahman batting and salary tables.

    python analysis.py            print the findings
    python analysis.py --plot     also write the charts to docs/
    python analysis.py --json     also write demo/data.json for the web page
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent
DATA = ROOT / "data"


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    # pandas reads gzip directly. The batting table is 8 MB as plain CSV and 2 MB compressed.
    batting = pd.read_csv(DATA / "Batting.csv.gz")
    salaries = pd.read_csv(DATA / "Salaries.csv.gz")
    return batting, salaries


def rate_per_600(numerator: pd.Series, at_bats: pd.Series) -> pd.Series:
    """Events per 600 at-bats, roughly one full season for an everyday player.

    Raw totals cannot be compared across eras. There were 8 teams playing
    about 30 games each in 1871 and 30 teams playing 162 now, so every
    counting stat has grown regardless of how the game is played. Dividing
    by at-bats removes that. Scaling to 600 turns the result into a number
    a fan can read: "a typical regular hit 20 home runs".
    """
    return 600 * numerator / at_bats


def league_by_year(batting: pd.DataFrame) -> pd.DataFrame:
    """Home run and strikeout rates for the whole league, one row per season."""
    # Sum first, then divide. Averaging each player's own rate would let a
    # pitcher with 2 at-bats count as much as a regular with 600.
    totals = batting.groupby("yearID")[["AB", "HR"]].sum(min_count=1)

    # Strikeouts were not always written down. In 1884, 70% of at-bats belong
    # to players with no strikeout figure. Dividing by every at-bat would count
    # those as zero strikeouts, so only at-bats with a figure are used, and a
    # season is left blank when that is less than half of them.
    recorded = batting[batting["SO"].notna()].groupby("yearID")[["AB", "SO"]].sum().reindex(totals.index)
    so_rate = rate_per_600(recorded["SO"], recorded["AB"])
    so_rate = so_rate.where(recorded["AB"] >= 0.5 * totals["AB"])

    return pd.DataFrame({
        "at_bats": totals["AB"],
        "hr_per_600": rate_per_600(totals["HR"], totals["AB"]),
        "so_per_600": so_rate,
    })


def team_vs_league(batting: pd.DataFrame, team: str) -> pd.DataFrame:
    """A team's home run rate next to the league's, for the seasons the team existed.

    Batting rows record the team a player was with, not the park the at-bat
    happened in, so this includes the team's road games. Half its games are
    at home, which is enough for a strong park effect to show.
    """
    team_totals = batting[batting["teamID"] == team].groupby("yearID")[["AB", "HR"]].sum()
    seasons = batting[batting["yearID"].isin(team_totals.index)]
    # Compare against everyone else, not the whole league. Otherwise the team
    # is partly being compared with itself.
    others = seasons[seasons["teamID"] != team].groupby("yearID")[["AB", "HR"]].sum()
    return pd.DataFrame({
        "team": rate_per_600(team_totals["HR"], team_totals["AB"]),
        "rest_of_league": rate_per_600(others["HR"], others["AB"]),
    })


def salary_by_year(salaries: pd.DataFrame) -> pd.DataFrame:
    grouped = salaries.groupby("yearID")["salary"]
    return pd.DataFrame({
        "players": grouped.count(),
        "median": grouped.median(),
        "mean": grouped.mean(),
        "top": grouped.max(),
        # Share of all salary dollars paid to the best paid tenth of players.
        "top_decile_share": grouped.apply(lambda s: s[s >= s.quantile(0.9)].sum() / s.sum()),
    })


def report(batting: pd.DataFrame, salaries: pd.DataFrame) -> dict[str, pd.DataFrame]:
    league = league_by_year(batting)
    rockies = team_vs_league(batting, "COL")
    pay = salary_by_year(salaries)

    first, last = league.index.min(), league.index.max()
    peak = league["hr_per_600"].idxmax()
    print(f"batting rows {len(batting):,}, seasons {first} to {last}")
    print(f"\nHome runs per 600 at-bats: {league.loc[first, 'hr_per_600']:.1f} in {first}, "
          f"{league.loc[1919, 'hr_per_600']:.1f} in 1919, {league.loc[1930, 'hr_per_600']:.1f} in 1930, "
          f"peak {league.loc[peak, 'hr_per_600']:.1f} in {peak}, {league.loc[last, 'hr_per_600']:.1f} in {last}")
    print(f"Strikeouts per 600 at-bats: {league.loc[1950, 'so_per_600']:.0f} in 1950, "
          f"{league.loc[2000, 'so_per_600']:.0f} in 2000, {league.loc[last, 'so_per_600']:.0f} in {last}")

    ahead = rockies["team"] > rockies["rest_of_league"]
    before, after = rockies.loc[:2001], rockies.loc[2002:]
    gap = lambda frame: (frame["team"] - frame["rest_of_league"]).mean()
    print(f"\nRockies above the rest of the league in {ahead.sum()} of {len(rockies)} seasons")
    print(f"  average gap 1993 to 2001: {gap(before):+.1f} home runs per 600 at-bats")
    print(f"  average gap 2002 onward:  {gap(after):+.1f}")

    start, end = pay.index.min(), pay.index.max()
    print(f"\nSalaries {start} to {end}:")
    print(f"  median ${pay.loc[start, 'median']:,.0f} to ${pay.loc[end, 'median']:,.0f} "
          f"({pay.loc[end, 'median'] / pay.loc[start, 'median']:.1f}x)")
    print(f"  mean   ${pay.loc[start, 'mean']:,.0f} to ${pay.loc[end, 'mean']:,.0f} "
          f"({pay.loc[end, 'mean'] / pay.loc[start, 'mean']:.1f}x)")
    print(f"  top tenth of players took {pay.loc[start, 'top_decile_share']:.0%} of salary in {start} "
          f"and {pay.loc[end, 'top_decile_share']:.0%} in {end}")
    return {"league": league, "rockies": rockies, "pay": pay}


def plot(frames: dict[str, pd.DataFrame]) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    INK, MUTED, GRID, BLUE, ORANGE = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230"
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.edgecolor": GRID,
        "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
        "axes.spines.right": False, "axes.spines.left": False, "axes.grid": True, "axes.grid.axis": "y",
        "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True, "figure.dpi": 160,
        "ytick.major.size": 0, "xtick.major.size": 3,
    })
    docs = ROOT / "docs"
    docs.mkdir(exist_ok=True)

    def note(ax, year, value, text, dx=0, dy=18):
        ax.annotate(text, (year, value), xytext=(dx, dy), textcoords="offset points", ha="center",
                    fontsize=8.5, color=MUTED, arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.7})

    # 1. Home runs across the whole history of the sport.
    league = frames["league"]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(league.index, league["hr_per_600"], color=BLUE, linewidth=2)
    hr = league["hr_per_600"]
    note(ax, 1920, hr[1920], "1920: live ball era begins", dx=-58, dy=44)
    note(ax, 1968, hr[1968], "1968: year of the pitcher", dy=-26)
    note(ax, 2000, hr[2000], "2000", dy=14)
    note(ax, 2019, hr[2019], "2019: record", dx=-14, dy=10)
    ax.set_title("Home runs went from rare to routine", loc="left", fontsize=12, pad=14)
    ax.set_ylabel("Home runs per 600 at-bats")
    ax.set_ylim(0, 28)
    ax.set_xlim(league.index.min(), league.index.max() + 1)
    fig.tight_layout()
    fig.savefig(docs / "home-runs.png")
    plt.close(fig)

    # 2. One team against everyone else.
    rockies = frames["rockies"]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(rockies.index, rockies["rest_of_league"], color=ORANGE, linewidth=2)
    ax.plot(rockies.index, rockies["team"], color=BLUE, linewidth=2)
    ax.axvline(2002, color=MUTED, linewidth=0.8, linestyle=(0, (4, 3)))
    ax.text(2002.4, 27.2, "2002: humidor installed", fontsize=8.5, color=MUTED, va="top")
    end = rockies.index.max()
    # Label the lines at their ends instead of using a legend.
    ax.text(end + 0.4, rockies["team"].iloc[-1], "Rockies", color=INK, va="center", fontsize=9)
    ax.text(end + 0.4, rockies["rest_of_league"].iloc[-1], "Rest of league", color=INK, va="center", fontsize=9)
    ax.set_title("The Rockies' home run edge disappeared after 2002", loc="left", fontsize=12, pad=14)
    ax.set_ylabel("Home runs per 600 at-bats")
    ax.set_ylim(10, 28)
    ax.set_xlim(rockies.index.min(), end + 6.5)
    fig.tight_layout()
    fig.savefig(docs / "rockies.png")
    plt.close(fig)

    # 3. Mean against median salary.
    pay = frames["pay"]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(pay.index, pay["mean"], color=BLUE, linewidth=2)
    ax.plot(pay.index, pay["median"], color=ORANGE, linewidth=2)
    end = pay.index.max()
    ax.text(end + 0.3, pay["mean"].iloc[-1], "Mean", color=INK, va="center", fontsize=9)
    ax.text(end + 0.3, pay["median"].iloc[-1], "Median", color=INK, va="center", fontsize=9)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v / 1e6:.0f}M" if v else "$0"))
    ax.set_title("The average salary pulled far ahead of the typical one", loc="left", fontsize=12, pad=14)
    ax.set_ylim(0, 5_000_000)
    ax.set_xlim(pay.index.min(), end + 3)
    fig.tight_layout()
    fig.savefig(docs / "salaries.png")
    plt.close(fig)
    print("\nwrote docs/home-runs.png, docs/rockies.png, docs/salaries.png")


def export(batting: pd.DataFrame, frames: dict[str, pd.DataFrame], path: Path = ROOT / "demo" / "data.json") -> None:
    """The numbers behind index.html: the league by season, and every team with 20 or more seasons."""
    def column(series, digits):
        return [None if pd.isna(v) else round(float(v), digits) for v in series]

    league, pay = frames["league"], frames["pay"]
    seasons = batting.groupby("teamID")["yearID"].nunique()
    teams = {}
    for team in sorted(seasons[seasons >= 20].index):
        rates = team_vs_league(batting, team)
        teams[team] = {"years": rates.index.tolist(), "team": column(rates["team"], 1), "rest": column(rates["rest_of_league"], 1)}
    data = {
        "league": {"years": league.index.tolist(), "hr": column(league["hr_per_600"], 1), "so": column(league["so_per_600"], 1)},
        "pay": {"years": pay.index.tolist(), "median": column(pay["median"], 0), "mean": column(pay["mean"], 0)},
        "teams": teams,
    }
    path.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False))
    print(f"\nwrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    batting_rows, salary_rows = load()
    results = report(batting_rows, salary_rows)
    if "--plot" in sys.argv[1:]:
        plot(results)
    if "--json" in sys.argv[1:]:
        export(batting_rows, results)
