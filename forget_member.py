"""Delete all records of one member and exclude them from future runs.

Usage: python forget_member.py <Discord user ID>
"""

import argparse
import os
import sys

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

from collect_history import make_author_code


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("user_id", type=int, help="Discord user ID, only digits")
    user_id = parser.parse_args().user_id

    load_dotenv()
    database_url = os.getenv("DATABASE_URL", "").strip()
    key = os.getenv("AUTHOR_HASH_KEY", "").strip()
    if not database_url or not key:
        sys.exit("DATABASE_URL or AUTHOR_HASH_KEY is empty. Check the .env file.")

    author = {"code": make_author_code(user_id, bytes.fromhex(key))}
    with create_engine(database_url).begin() as connection:  # both steps or none
        connection.execute(
            text("INSERT INTO opt_outs (author_code) VALUES (:code) ON CONFLICT DO NOTHING"),
            author,
        )
        deleted = connection.execute(
            text("DELETE FROM messages WHERE author_code = :code"), author
        ).rowcount
    print(f"Deleted {deleted} records. The collector will skip this member from now on.")
    print("Run analyze_activity.py again to update the reports.")


if __name__ == "__main__":
    main()
