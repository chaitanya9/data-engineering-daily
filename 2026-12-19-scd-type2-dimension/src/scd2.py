"""SCD Type 2 customer dimension, using sqlite so it runs anywhere.

Each daily snapshot is compared with the current row for that customer.
If a tracked column (city or segment) changed, the old row is closed
and a new row is opened. Name is not tracked here on purpose, so a
name spelling fix updates the current row instead of making history.
"""
import csv
import sqlite3
from datetime import date, timedelta
from pathlib import Path

TRACKED = ("city", "segment")


def create_table(conn):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS dim_customer (
            customer_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            city TEXT NOT NULL,
            segment TEXT NOT NULL,
            effective_from TEXT NOT NULL,
            effective_to TEXT,
            is_current INTEGER NOT NULL
        )
        """
    )


def _insert(conn, row, effective_from):
    conn.execute(
        "INSERT INTO dim_customer VALUES (?, ?, ?, ?, ?, NULL, 1)",
        (row["customer_id"], row["name"], row["city"], row["segment"],
         effective_from),
    )


def apply_snapshot(conn, csv_path, effective_date):
    """Apply one daily snapshot. Returns (new, changed, unchanged)."""
    new = changed = unchanged = 0
    day_before = (date.fromisoformat(effective_date)
                  - timedelta(days=1)).isoformat()
    with open(csv_path, newline="") as f:
        for row in csv.DictReader(f):
            row["customer_id"] = int(row["customer_id"])
            current = conn.execute(
                "SELECT name, city, segment FROM dim_customer "
                "WHERE customer_id = ? AND is_current = 1",
                (row["customer_id"],),
            ).fetchone()
            if current is None:
                _insert(conn, row, effective_date)
                new += 1
            elif any(current[1 + i] != row[col]
                     for i, col in enumerate(TRACKED)):
                conn.execute(
                    "UPDATE dim_customer SET effective_to = ?, "
                    "is_current = 0 WHERE customer_id = ? AND is_current = 1",
                    (day_before, row["customer_id"]),
                )
                _insert(conn, row, effective_date)
                changed += 1
            else:
                if current[0] != row["name"]:
                    conn.execute(
                        "UPDATE dim_customer SET name = ? "
                        "WHERE customer_id = ? AND is_current = 1",
                        (row["name"], row["customer_id"]),
                    )
                unchanged += 1
    conn.commit()
    return new, changed, unchanged


def customer_as_of(conn, customer_id, on_date):
    """Point-in-time lookup: the row that was true on a given date."""
    return conn.execute(
        "SELECT name, city, segment FROM dim_customer "
        "WHERE customer_id = ? AND effective_from <= ? "
        "AND (effective_to IS NULL OR effective_to >= ?)",
        (customer_id, on_date, on_date),
    ).fetchone()


if __name__ == "__main__":
    data = Path(__file__).resolve().parent.parent / "data"
    conn = sqlite3.connect(":memory:")
    create_table(conn)
    print("day 1:", apply_snapshot(conn, data / "customers_day1.csv",
                                   "2026-12-01"))
    print("day 2:", apply_snapshot(conn, data / "customers_day2.csv",
                                   "2026-12-10"))
    for row in conn.execute(
            "SELECT * FROM dim_customer ORDER BY customer_id, effective_from"):
        print(row)
