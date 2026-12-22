"""dbt-style incremental model, simulated with sqlite.

I do not use dbt at work, so I built this to practice the pattern by
hand: an incremental model only reads rows newer than what is already
in the target, then merges them on a unique key. The test helpers at
the bottom mimic dbt's unique / not_null / accepted_values tests.
"""
import csv
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")


def load_csv(conn, table, path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    conn.execute(f"drop table if exists {table}")
    conn.execute(
        f"create table {table} (order_id int, customer_id int, "
        "status text, amount real, updated_at text)"
    )
    conn.executemany(
        f"insert into {table} values (?, ?, ?, ?, ?)",
        [(r["order_id"], r["customer_id"], r["status"], r["amount"],
          r["updated_at"]) for r in rows],
    )


def create_target(conn):
    conn.execute("drop table if exists fct_orders")
    conn.execute(
        "create table fct_orders (order_id int primary key, "
        "customer_id int, status text, amount real, updated_at text)"
    )


def run_incremental(conn, source_table):
    """Merge new/changed rows from source_table into fct_orders.

    Like a dbt incremental model with unique_key='order_id':
    - only rows with updated_at greater than the target max are read
      (the is_incremental() filter),
    - duplicates inside the batch keep the latest row per order_id,
    - existing order_ids are updated, new ones inserted.
    Returns how many rows were merged.
    """
    cur = conn.execute("select max(updated_at) from fct_orders")
    watermark = cur.fetchone()[0] or "1970-01-01 00:00:00"

    conn.execute("drop table if exists _batch")
    conn.execute(
        "create temp table _batch as "
        "select * from ("
        "  select *, row_number() over ("
        "    partition by order_id order by updated_at desc) as rn"
        f"  from {source_table} where updated_at > ?"
        ") where rn = 1",
        (watermark,),
    )
    merged = conn.execute("select count(*) from _batch").fetchone()[0]
    conn.execute(
        "insert into fct_orders (order_id, customer_id, status, amount, updated_at) "
        "select order_id, customer_id, status, amount, updated_at from _batch "
        "where true "
        "on conflict(order_id) do update set "
        "customer_id = excluded.customer_id, status = excluded.status, "
        "amount = excluded.amount, updated_at = excluded.updated_at"
    )
    conn.commit()
    return merged


# --- dbt-style generic tests: each returns the number of failing rows ---

def test_unique(conn, table, column):
    return conn.execute(
        f"select count(*) from (select {column} from {table} "
        f"group by {column} having count(*) > 1)"
    ).fetchone()[0]


def test_not_null(conn, table, column):
    return conn.execute(
        f"select count(*) from {table} where {column} is null"
    ).fetchone()[0]


def test_accepted_values(conn, table, column, values):
    marks = ",".join("?" * len(values))
    return conn.execute(
        f"select count(*) from {table} where {column} not in ({marks})",
        values,
    ).fetchone()[0]


def main():
    conn = sqlite3.connect(":memory:")
    create_target(conn)
    load_csv(conn, "stg_day1", os.path.join(DATA, "orders_day1.csv"))
    print("day 1 merged:", run_incremental(conn, "stg_day1"))
    load_csv(conn, "stg_day2", os.path.join(DATA, "orders_day2.csv"))
    print("day 2 merged:", run_incremental(conn, "stg_day2"))
    print("day 2 rerun merged:", run_incremental(conn, "stg_day2"))
    for row in conn.execute("select * from fct_orders order by order_id"):
        print(row)
    print("unique failures:", test_unique(conn, "fct_orders", "order_id"))
    print("not_null failures:", test_not_null(conn, "fct_orders", "customer_id"))
    print("accepted_values failures:",
          test_accepted_values(conn, "fct_orders", "status",
                               ["placed", "shipped", "cancelled"]))


if __name__ == "__main__":
    main()
