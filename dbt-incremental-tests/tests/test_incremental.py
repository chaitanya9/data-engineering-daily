import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from incremental_model import (  # noqa: E402
    DATA, create_target, load_csv, run_incremental,
    test_accepted_values, test_not_null, test_unique,
)


class TestIncremental(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        create_target(self.conn)
        load_csv(self.conn, "stg_day1", os.path.join(DATA, "orders_day1.csv"))
        load_csv(self.conn, "stg_day2", os.path.join(DATA, "orders_day2.csv"))

    def rows(self):
        return self.conn.execute(
            "select order_id, status, amount from fct_orders order by order_id"
        ).fetchall()

    def test_first_load_inserts_all(self):
        self.assertEqual(run_incremental(self.conn, "stg_day1"), 3)
        self.assertEqual(len(self.rows()), 3)

    def test_incremental_updates_and_inserts_only_newer(self):
        run_incremental(self.conn, "stg_day1")
        # Day 2: order 2 changed, order 3 is unchanged (same updated_at,
        # filtered out by the watermark), order 4 is new and duplicated
        # in the batch, so 2 rows merge.
        self.assertEqual(run_incremental(self.conn, "stg_day2"), 2)
        self.assertEqual(
            self.rows(),
            [(1, "placed", 50.0), (2, "shipped", 75.5),
             (3, "shipped", 20.0), (4, "placed", 99.99)],
        )

    def test_rerun_is_idempotent(self):
        run_incremental(self.conn, "stg_day1")
        run_incremental(self.conn, "stg_day2")
        before = self.rows()
        # Watermark moved past day 2, so a rerun merges nothing.
        self.assertEqual(run_incremental(self.conn, "stg_day2"), 0)
        self.assertEqual(self.rows(), before)

    def test_generic_tests_pass_on_clean_data(self):
        run_incremental(self.conn, "stg_day1")
        run_incremental(self.conn, "stg_day2")
        self.assertEqual(test_unique(self.conn, "fct_orders", "order_id"), 0)
        self.assertEqual(test_not_null(self.conn, "fct_orders", "customer_id"), 0)
        self.assertEqual(
            test_accepted_values(self.conn, "fct_orders", "status",
                                 ["placed", "shipped", "cancelled"]), 0)

    def test_generic_tests_catch_bad_data(self):
        self.conn.execute(
            "insert into fct_orders values (9, null, 'lost', 1.0, '2026-12-20')")
        self.assertEqual(test_not_null(self.conn, "fct_orders", "customer_id"), 1)
        self.assertEqual(
            test_accepted_values(self.conn, "fct_orders", "status",
                                 ["placed", "shipped", "cancelled"]), 1)


if __name__ == "__main__":
    unittest.main()
