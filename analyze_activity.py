"""Analyze community activity: weekly pulse, seasons, retention and peak hours.

Reads the messages table, prints a summary and writes charts and tables
to reports/. Only totals leave this script, never single members.
"""

import hashlib
import hmac
import math
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to files, no window

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from matplotlib.colors import LinearSegmentedColormap
from scipy.signal import find_peaks, peak_widths
from sqlalchemy import create_engine

TIMEZONE = "Europe/Berlin"
REPORTS = Path("reports")
MIN_GROUP = 5  # groups of 1-4 people are hidden in every table

# Season rule: a clear peak of weekly active members
MIN_PROMINENCE = 0.15  # the peak rises above its surroundings by 15% of the record week
MIN_RATIO = 1.5  # and is at least 1.5 times higher than the quiet weeks around it

MAIN_SHARE = 0.5  # main season: at least half as many members as the largest one

DELETED_ACCOUNT_ID = 456226577798135808  # Discord shows all deleted users under this ID

BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

QUERY = """
    SELECT m.author_code, m.created_at, c.is_hidden
    FROM messages AS m
    JOIN channels AS c ON c.channel_id = m.channel_id
"""


def load_messages(database_url: str) -> pd.DataFrame:
    """Load messages and add local calendar columns."""
    messages = pd.read_sql(QUERY, create_engine(database_url))
    if messages.empty:
        sys.exit("The messages table is empty. Run collect_history.py first.")
    local = pd.to_datetime(messages["created_at"], utc=True).dt.tz_convert(TIMEZONE)
    messages["hour"] = local.dt.hour
    messages["weekday"] = local.dt.day_of_week
    messages["day"] = local.dt.tz_localize(None).dt.normalize()
    messages["week"] = messages["day"] - pd.to_timedelta(messages["weekday"], unit="D")
    messages["month"] = messages["day"].dt.to_period("M")
    return messages


def drop_deleted_accounts(messages: pd.DataFrame, key: str) -> pd.DataFrame:
    """Remove deleted accounts: many former members look like one very active person."""
    code = hmac.new(
        bytes.fromhex(key), str(DELETED_ACCOUNT_ID).encode(), hashlib.sha256
    ).hexdigest()
    is_deleted = messages["author_code"] == code
    print(f"Left out: {is_deleted.sum()} messages of deleted accounts")
    return messages[~is_deleted]


def count_weekly(messages: pd.DataFrame) -> pd.DataFrame:
    """Count messages and active members per week, without the unfinished last week."""
    weekly = messages.groupby("week").agg(
        messages=("author_code", "size"), members=("author_code", "nunique")
    )
    all_weeks = pd.date_range(weekly.index.min(), weekly.index.max(), freq="7D")
    return weekly.reindex(all_weeks, fill_value=0).rename_axis("week").iloc[:-1]


def find_seasons(members: pd.Series) -> pd.DataFrame:
    """Find activity peaks; a season lasts while activity is above half of the peak."""
    smooth = members.rolling(3, center=True, min_periods=1).mean().to_numpy()
    values = np.concatenate([[0.0], smooth])  # the server started from zero
    peaks, info = find_peaks(values, prominence=MIN_PROMINENCE * values.max())
    quiet_level = values[peaks] - info["prominences"]
    clear = values[peaks] >= MIN_RATIO * quiet_level
    peaks, strength = peaks[clear], info["prominences"][clear]
    _, _, left, right = peak_widths(values, peaks, rel_height=0.5)

    chosen: list[tuple[int, int, int]] = []
    for i in np.argsort(-strength):  # strongest first, drop peaks inside a longer season
        start, end = math.ceil(left[i]) - 1, math.floor(right[i]) - 1
        if all(end < other[0] or start > other[1] for other in chosen):
            chosen.append((max(start, 0), end, peaks[i] - 1))
    seasons = pd.DataFrame(sorted(chosen), columns=["start", "end", "peak"])
    seasons.index = pd.RangeIndex(1, len(seasons) + 1, name="season")
    for column in ["start", "end", "peak"]:
        seasons[column] = members.index[seasons[column].to_numpy(dtype=int)]
    seasons["end"] += pd.Timedelta(days=6)  # Sunday of the last week
    return seasons


def percent(part: int, total: int) -> float:
    """Return a percentage, or nothing if the group is too small to show."""
    if total < MIN_GROUP or 0 < part < MIN_GROUP:
        return float("nan")
    return round(100 * part / total, 1)


def measure_seasons(messages: pd.DataFrame, seasons: pd.DataFrame) -> pd.DataFrame:
    """Measure size, newcomers and retention of every season."""
    first_day = messages.groupby("author_code")["day"].min()
    last_day = messages["day"].max()

    def members_between(start: pd.Timestamp, end: pd.Timestamp) -> set[str]:
        inside = messages["day"].between(start, end)
        return set(messages.loc[inside, "author_code"])

    members = {
        number: members_between(season["start"], season["end"])
        for number, season in seasons.iterrows()
    }
    largest = max(len(group) for group in members.values())
    main = [n for n, group in members.items() if len(group) >= MAIN_SHARE * largest]

    rows = []
    for number, season in seasons.iterrows():
        group = members[number]
        newcomers = sum(first_day[code] >= season["start"] for code in group)
        row = {
            "season": number,
            "kind": "main" if number in main else "small",
            "start": season["start"].date(),
            "end": season["end"].date(),
            "weeks": ((season["end"] - season["start"]).days + 1) // 7,
            "messages": int(messages["day"].between(season["start"], season["end"]).sum()),
            "members": len(group),
            "newcomers_pct": percent(newcomers, len(group)),
            "stayed_pct": float("nan"),
            "returned_pct": float("nan"),
            "note": "",
        }
        after_start = season["end"] + pd.Timedelta(days=29)
        after_end = season["end"] + pd.Timedelta(days=56)
        next_start = seasons["start"].get(number + 1, pd.Timestamp.max)
        if after_end >= next_start:
            row["note"] = "next peak too early"
        elif after_end > last_day:
            row["note"] = "too recent"
        else:
            stayed = len(group & members_between(after_start, after_end))
            row["stayed_pct"] = percent(stayed, len(group))
            if 0 < stayed < MIN_GROUP:
                row["note"] = f"fewer than {MIN_GROUP} stayed"
        later_main = [n for n in main if n > number]
        if later_main:
            back = group & members[later_main[0]]
            row["returned_pct"] = percent(len(back), len(group))
        rows.append(row)
    return pd.DataFrame(rows).set_index("season")


def count_monthly(messages: pd.DataFrame) -> pd.DataFrame:
    """Calculate MAU, average DAU and stickiness (DAU / MAU) per month."""
    monthly = messages.groupby("month").agg(
        messages=("author_code", "size"), mau=("author_code", "nunique")
    )
    daily = messages.groupby("day")["author_code"].nunique()
    daily_sum = daily.groupby(daily.index.to_period("M")).sum()
    monthly["avg_dau"] = (daily_sum / monthly.index.days_in_month).round(1)
    monthly["stickiness_pct"] = (100 * monthly["avg_dau"] / monthly["mau"]).round(1)
    return monthly.iloc[1:-1]  # the first and the last month are incomplete


def hide_small(table: pd.DataFrame, column: str) -> pd.DataFrame:
    """Blank all numbers of rows that describe 1-4 people."""
    result = table.copy()
    small = result[column].between(1, MIN_GROUP - 1)
    for name in result.select_dtypes("number").columns:
        if pd.api.types.is_integer_dtype(result[name]):
            result[name] = result[name].astype("Int64")  # whole numbers that allow gaps
        result.loc[small, name] = pd.NA
    return result


def style_axis(axis: plt.Axes, title: str) -> None:
    axis.set_title(title, loc="left", color=INK, fontsize=12, fontweight="bold")
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.spines["bottom"].set_color(GRID)
    axis.tick_params(colors=MUTED, length=0)
    axis.grid(axis="y", color=GRID, linewidth=0.8)
    axis.set_axisbelow(True)


def plot_weekly(weekly: pd.DataFrame, seasons: pd.DataFrame) -> None:
    figure, axes = plt.subplots(2, 1, figsize=(11, 6.5), sharex=True)
    for axis, column, title in [
        (axes[0], "members", "Members who wrote, per week"),
        (axes[1], "messages", "Messages per week"),
    ]:
        axis.plot(weekly.index, weekly[column].astype("Float64").to_numpy(float, na_value=np.nan),
                  color=BLUE, linewidth=2)
        style_axis(axis, title)
        axis.set_ylim(0, weekly[column].max() * 1.15)
        for number, season in seasons.iterrows():
            axis.axvspan(season["start"], season["end"], color=ORANGE, alpha=0.16, lw=0)
            if axis is axes[0]:
                middle = season["start"] + (season["end"] - season["start"]) / 2
                axis.text(middle, weekly[column].max() * 1.08, str(number),
                          ha="center", color=INK, fontsize=10)
    figure.text(0.01, 0.005, "Shaded: activity peaks found by rule, numbered in order. "
                "Deleted channels are missing, so early years are understated.",
                color=MUTED, fontsize=9)
    figure.tight_layout(rect=(0, 0.03, 1, 1))
    figure.savefig(REPORTS / "01_weekly_activity.png", dpi=150)
    plt.close(figure)


def plot_hours(messages: pd.DataFrame) -> None:
    """Count every member once per hour, so that one long chat does not dominate."""
    counts = (
        messages.drop_duplicates(["author_code", "day", "hour"])
        .groupby(["weekday", "hour"]).size().unstack(fill_value=0)
        .reindex(index=range(7), columns=range(24), fill_value=0)
    )
    share = 100 * counts / counts.to_numpy().sum()
    colors = LinearSegmentedColormap.from_list("blues", ["#f3f8fe", BLUE, "#0b2f5c"])
    figure, axis = plt.subplots(figsize=(11, 3.9))
    image = axis.pcolormesh(share, cmap=colors, edgecolors="white", linewidth=2)
    axis.set_yticks(np.arange(7) + 0.5, WEEKDAYS)
    axis.set_xticks(np.arange(24) + 0.5, range(24))
    axis.invert_yaxis()
    axis.set_xlabel(f"Hour of the day ({TIMEZONE})", color=MUTED)
    style_axis(axis, "When members are around: share of all active member-hours, %")
    axis.grid(False)
    axis.spines["bottom"].set_visible(False)
    bar = figure.colorbar(image, ax=axis, pad=0.02)
    bar.outline.set_visible(False)
    bar.ax.tick_params(colors=MUTED, length=0)
    figure.tight_layout()
    figure.savefig(REPORTS / "02_active_hours.png", dpi=150)
    plt.close(figure)


def plot_retention(table: pd.DataFrame) -> None:
    """Show what remains after the main seasons."""
    table = table[table["kind"] == "main"]
    figure, axis = plt.subplots(figsize=(11, 4.2))
    positions = np.arange(len(table))
    for offset, column, color, label in [
        (-0.17, "stayed_pct", BLUE, "Still writing 5-8 weeks later"),
        (0.17, "returned_pct", ORANGE, "Came back for the next main season"),
    ]:
        bars = axis.bar(
            positions + offset, table[column].fillna(0), width=0.31, color=color, label=label
        )
        labels = [f"{value:.0f}%" if value == value else "" for value in table[column]]
        if column == "stayed_pct":
            labels = [label or note.replace(" ", "\n", 2)
                      for label, note in zip(labels, table["note"])]
        axis.bar_label(bars, labels=labels, color=INK, fontsize=9, padding=2)
    names = [f"{n}\n{row.start:%b %Y}\n{row.members} members" for n, row in table.iterrows()]
    axis.set_xticks(positions, names)
    style_axis(axis, "What remains after a main season, % of its members")
    axis.set_ylim(0, 110)
    axis.legend(frameon=False, loc="upper right", ncols=2, labelcolor=INK)
    figure.text(0.01, 0.01, "Main season: a peak with at least half as many members as the "
                "largest one. The last season has no next one yet.", color=MUTED, fontsize=9)
    figure.tight_layout(rect=(0, 0.04, 1, 1))
    figure.savefig(REPORTS / "03_season_retention.png", dpi=150)
    plt.close(figure)


def print_overview(messages: pd.DataFrame) -> None:
    per_author = messages["author_code"].value_counts()
    top = math.ceil(len(per_author) * 0.1)
    until = pd.Timestamp("2026-12-22")
    print(f"Messages: {len(messages)}, members who ever wrote: {len(per_author)}")
    print(f"Period: {messages['day'].min().date()} - {messages['day'].max().date()}")
    print(f"Top 10% of members ({top}) wrote "
          f"{100 * per_author.head(top).sum() / len(messages):.1f}% of messages")
    print(f"Wrote only on one day: "
          f"{100 * (messages.groupby('author_code')['day'].nunique() == 1).mean():.1f}% of members")
    for days in (1, 7, 28):
        inside = messages["day"].between(until - pd.Timedelta(days=days - 1), until)
        members = messages.loc[inside, "author_code"].nunique()
        print(f"Members in the {days} day(s) up to 2026-12-22: {members}")


def main() -> None:
    load_dotenv()
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        sys.exit("DATABASE_URL is empty. Check the .env file.")
    key = os.getenv("AUTHOR_HASH_KEY", "").strip()
    if not key:
        sys.exit("AUTHOR_HASH_KEY is empty. Check the .env file.")
    REPORTS.mkdir(exist_ok=True)

    messages = drop_deleted_accounts(load_messages(database_url), key)
    weekly = count_weekly(messages)
    seasons = find_seasons(weekly["members"])
    if seasons.empty:
        sys.exit("No clear activity peaks found. Lower MIN_PROMINENCE or MIN_RATIO.")
    season_table = hide_small(measure_seasons(messages, seasons), "members")
    monthly = hide_small(count_monthly(messages), "mau")
    weekly_public = hide_small(weekly, "members")

    print_overview(messages)
    print("\nActivity peaks (seasons)")
    print(season_table.to_string(na_rep="-"))
    print("\nMonths")
    print(monthly.to_string(na_rep="-"))

    weekly_public.to_csv(REPORTS / "weekly.csv")
    season_table.to_csv(REPORTS / "seasons.csv")
    monthly.to_csv(REPORTS / "monthly.csv")
    plot_weekly(weekly_public, seasons)
    plot_hours(messages)
    plot_retention(season_table)
    print(f"\nCharts and tables are in {REPORTS.resolve()}")


if __name__ == "__main__":
    main()
