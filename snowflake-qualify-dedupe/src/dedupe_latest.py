"""Keep only the latest update per customer.

I wrote the Snowflake version with QUALIFY in sql/snowflake_qualify.sql.
I do not have a Snowflake account to run it on, so this script runs the
same idea in sqlite: number the rows per customer, newest first, and
keep row number 1. The only difference is that sqlite needs a subquery
where Snowflake lets me filter on the window function directly.
"""

import csv
import sqlite3
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "customer_updates.csv"


def dedupe_latest(rows):
    """Return (kept_rows, dropped_count) keeping the newest row per customer.

    Newest means the largest updated_at. If two updates for the same
    customer have the same updated_at, the larger update_id wins, so the
    result does not depend on the order rows happen to arrive in.
    """
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE customer_updates (
            update_id INTEGER,
            customer_id INTEGER,
            email TEXT,
            city TEXT,
            updated_at TEXT
        )
        """
    )
    conn.executemany(
        "INSERT INTO customer_updates VALUES (:update_id, :customer_id, :email, :city, :updated_at)",
        rows,
    )
    kept = conn.execute(
        """
        SELECT update_id, customer_id, email, city, updated_at
        FROM (
            SELECT *,
                   ROW_NUMBER() OVER (
                       PARTITION BY customer_id
                       ORDER BY updated_at DESC, update_id DESC
                   ) AS rn
            FROM customer_updates
        )
        WHERE rn = 1
        ORDER BY customer_id
        """
    ).fetchall()
    conn.close()
    kept = [dict(row) for row in kept]
    return kept, len(rows) - len(kept)


def load_rows(path=DATA_FILE):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["update_id"] = int(row["update_id"])
        row["customer_id"] = int(row["customer_id"])
    return rows


def main():
    rows = load_rows()
    kept, dropped = dedupe_latest(rows)
    print(f"{len(rows)} updates in, {len(kept)} customers kept, {dropped} older updates dropped")
    for row in kept:
        print(row["customer_id"], row["email"], row["city"], row["updated_at"])


if __name__ == "__main__":
    main()
