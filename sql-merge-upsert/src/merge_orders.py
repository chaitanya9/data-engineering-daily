"""Merge a staging batch of orders into a target table.

Practice project: the same pattern as a Snowflake MERGE or a dbt
incremental model with a unique_key, written in plain SQL on SQLite
so it runs with only the Python standard library.
"""

import csv
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent


def create_tables(conn):
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS orders (
            order_id   INTEGER PRIMARY KEY,
            customer_id INTEGER NOT NULL,
            status     TEXT NOT NULL,
            amount     REAL NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS orders_staging (
            order_id   INTEGER NOT NULL,
            customer_id INTEGER NOT NULL,
            status     TEXT NOT NULL,
            amount     REAL NOT NULL,
            updated_at TEXT NOT NULL
        );
        """
    )


def load_staging(conn, csv_path):
    """Replace the staging table with the rows from one CSV batch."""
    conn.execute("DELETE FROM orders_staging")
    with open(csv_path, newline="", encoding="utf-8") as f:
        rows = [
            (
                int(r["order_id"]),
                int(r["customer_id"]),
                r["status"],
                float(r["amount"]),
                r["updated_at"],
            )
            for r in csv.DictReader(f)
        ]
    conn.executemany("INSERT INTO orders_staging VALUES (?, ?, ?, ?, ?)", rows)
    return len(rows)


def merge(conn):
    """Merge staging into orders. Returns (inserted, updated, skipped).

    A staging row can repeat an order_id (for example a status change
    sent twice in one file). I keep only the newest copy per order_id
    before merging, using row_number().
    """
    deduped = """
        SELECT order_id, customer_id, status, amount, updated_at
        FROM (
            SELECT *,
                   ROW_NUMBER() OVER (
                       PARTITION BY order_id ORDER BY updated_at DESC
                   ) AS rn
            FROM orders_staging
        )
        WHERE rn = 1
    """

    inserted = conn.execute(
        f"""
        INSERT INTO orders (order_id, customer_id, status, amount, updated_at)
        SELECT s.order_id, s.customer_id, s.status, s.amount, s.updated_at
        FROM ({deduped}) s
        WHERE NOT EXISTS (
            SELECT 1 FROM orders o WHERE o.order_id = s.order_id
        )
        """
    ).rowcount

    updated = conn.execute(
        f"""
        UPDATE orders
        SET customer_id = s.customer_id,
            status = s.status,
            amount = s.amount,
            updated_at = s.updated_at
        FROM ({deduped}) s
        WHERE orders.order_id = s.order_id
          AND (orders.customer_id <> s.customer_id
               OR orders.status <> s.status
               OR orders.amount <> s.amount)
        """
    ).rowcount

    total = conn.execute(f"SELECT COUNT(*) FROM ({deduped})").fetchone()[0]
    skipped = total - inserted - updated
    conn.commit()
    return inserted, updated, skipped


def run_batch(conn, csv_path):
    loaded = load_staging(conn, csv_path)
    inserted, updated, skipped = merge(conn)
    print(
        f"{Path(csv_path).name}: loaded={loaded} "
        f"inserted={inserted} updated={updated} skipped={skipped}"
    )
    return inserted, updated, skipped


def main():
    conn = sqlite3.connect(":memory:")
    create_tables(conn)
    run_batch(conn, BASE / "data" / "orders_batch_1.csv")
    run_batch(conn, BASE / "data" / "orders_batch_2.csv")
    # Running the same batch again should change nothing.
    run_batch(conn, BASE / "data" / "orders_batch_2.csv")
    print("\norders table:")
    for row in conn.execute(
        "SELECT order_id, customer_id, status, amount, updated_at "
        "FROM orders ORDER BY order_id"
    ):
        print(row)


if __name__ == "__main__":
    main()
