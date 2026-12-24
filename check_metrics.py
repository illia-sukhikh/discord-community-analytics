"""Calculate the main metrics again in SQL and compare them with the pandas results."""

import hashlib
import hmac
import os
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import Connection, create_engine, text

DELETED_ACCOUNT_ID = 456226577798135808
TOLERANCE = 0.11  # pandas and PostgreSQL may round the last digit differently


def run_query(connection: Connection, file_name: str, deleted_code: str) -> pd.DataFrame:
    """Run a query from the sql folder; the first column becomes the index."""
    query = text(Path("sql", file_name).read_text(encoding="utf-8"))
    result = pd.read_sql(query, connection, params={"deleted_code": deleted_code})
    return result.set_index(result.columns[0]).astype(float)


def create_seasons_table(connection: Connection, seasons: pd.DataFrame) -> None:
    """Load the season dates into a table that disappears after the check."""
    connection.execute(text(
        "CREATE TEMPORARY TABLE seasons "
        "(season INT, kind TEXT, start_day DATE, end_day DATE)"
    ))
    rows = seasons.reset_index()[["season", "kind", "start", "end"]].to_dict("records")
    connection.execute(
        text("INSERT INTO seasons VALUES (:season, :kind, :start, :end)"), rows
    )


def compare(name: str, from_pandas: pd.DataFrame, from_sql: pd.DataFrame) -> bool:
    """Compare every number that pandas published; print the result."""
    columns = list(from_sql.columns)
    left = from_pandas[columns].astype(float)
    right = from_sql.reindex(left.index)
    published = left.notna()
    different = published & ~((left - right).abs() <= TOLERANCE)
    print(f"{name}: compared {int(published.to_numpy().sum())} numbers, "
          f"different: {int(different.to_numpy().sum())}")
    for column in columns:
        for row in left.index[different[column]]:
            print(f"    {row} {column}: pandas {left.at[row, column]}, "
                  f"SQL {right.at[row, column]}")
    return not different.to_numpy().any()


def main() -> None:
    load_dotenv()
    database_url = os.getenv("DATABASE_URL", "").strip()
    key = os.getenv("AUTHOR_HASH_KEY", "").strip()
    if not database_url or not key:
        sys.exit("DATABASE_URL or AUTHOR_HASH_KEY is empty. Check the .env file.")
    if not Path("reports", "seasons.csv").exists():
        sys.exit("No reports yet. Run analyze_activity.py first.")
    deleted_code = hmac.new(
        bytes.fromhex(key), str(DELETED_ACCOUNT_ID).encode(), hashlib.sha256
    ).hexdigest()
    monthly = pd.read_csv("reports/monthly.csv", index_col="month")
    seasons = pd.read_csv("reports/seasons.csv", index_col="season")

    with create_engine(database_url).connect() as connection:
        monthly_sql = run_query(connection, "02_monthly_metrics.sql", deleted_code)
        create_seasons_table(connection, seasons)
        seasons_sql = run_query(connection, "03_season_retention.sql", deleted_code)

    months_match = compare("Months", monthly, monthly_sql)
    seasons_match = compare("Seasons", seasons, seasons_sql)
    if months_match and seasons_match:
        print("OK: pandas and SQL agree.")
    else:
        sys.exit("The results differ. Run analyze_activity.py again, then repeat the check.")


if __name__ == "__main__":
    main()
