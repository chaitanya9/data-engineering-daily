import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from merge_orders import create_tables, run_batch  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "data"


class TestMerge(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        create_tables(self.conn)

    def orders(self):
        return self.conn.execute(
            "SELECT order_id, status, amount FROM orders ORDER BY order_id"
        ).fetchall()

    def test_first_batch_inserts_all(self):
        inserted, updated, skipped = run_batch(
            self.conn, DATA / "orders_batch_1.csv"
        )
        self.assertEqual((inserted, updated, skipped), (3, 0, 0))
        self.assertEqual(len(self.orders()), 3)

    def test_second_batch_updates_inserts_and_skips(self):
        run_batch(self.conn, DATA / "orders_batch_1.csv")
        inserted, updated, skipped = run_batch(
            self.conn, DATA / "orders_batch_2.csv"
        )
        # order 4 is new, order 2 changed to shipped, order 3 is unchanged.
        self.assertEqual((inserted, updated, skipped), (1, 1, 1))

    def test_duplicate_in_batch_keeps_newest(self):
        run_batch(self.conn, DATA / "orders_batch_1.csv")
        run_batch(self.conn, DATA / "orders_batch_2.csv")
        status = self.conn.execute(
            "SELECT status FROM orders WHERE order_id = 2"
        ).fetchone()[0]
        self.assertEqual(status, "shipped")

    def test_running_same_batch_twice_changes_nothing(self):
        run_batch(self.conn, DATA / "orders_batch_1.csv")
        run_batch(self.conn, DATA / "orders_batch_2.csv")
        before = self.orders()
        inserted, updated, skipped = run_batch(
            self.conn, DATA / "orders_batch_2.csv"
        )
        self.assertEqual((inserted, updated), (0, 0))
        self.assertEqual(skipped, 3)
        self.assertEqual(self.orders(), before)


if __name__ == "__main__":
    unittest.main()
