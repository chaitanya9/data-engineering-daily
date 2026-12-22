import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from scd2 import apply_snapshot, create_table, customer_as_of  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "data"


class TestScd2(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        create_table(self.conn)
        apply_snapshot(self.conn, DATA / "customers_day1.csv", "2026-12-01")

    def test_first_snapshot_inserts_everyone_as_current(self):
        rows = self.conn.execute(
            "SELECT COUNT(*) FROM dim_customer WHERE is_current = 1"
        ).fetchone()[0]
        self.assertEqual(rows, 3)

    def test_changed_city_closes_old_row_and_opens_new_one(self):
        new, changed, unchanged = apply_snapshot(
            self.conn, DATA / "customers_day2.csv", "2026-12-10")
        # Dan is new, Asha moved city, Cara changed segment, Ben unchanged.
        self.assertEqual((new, changed, unchanged), (1, 2, 1))
        asha = self.conn.execute(
            "SELECT city, effective_from, effective_to, is_current "
            "FROM dim_customer WHERE customer_id = 1 ORDER BY effective_from"
        ).fetchall()
        self.assertEqual(asha, [("Austin", "2026-12-01", "2026-12-09", 0),
                                ("Denver", "2026-12-10", None, 1)])

    def test_unchanged_customer_keeps_one_row(self):
        apply_snapshot(self.conn, DATA / "customers_day2.csv", "2026-12-10")
        count = self.conn.execute(
            "SELECT COUNT(*) FROM dim_customer WHERE customer_id = 2"
        ).fetchone()[0]
        self.assertEqual(count, 1)

    def test_point_in_time_lookup(self):
        apply_snapshot(self.conn, DATA / "customers_day2.csv", "2026-12-10")
        self.assertEqual(customer_as_of(self.conn, 1, "2026-12-05")[1],
                         "Austin")
        self.assertEqual(customer_as_of(self.conn, 1, "2026-12-15")[1],
                         "Denver")

    def test_reapplying_same_snapshot_adds_no_history(self):
        apply_snapshot(self.conn, DATA / "customers_day2.csv", "2026-12-10")
        before = self.conn.execute(
            "SELECT COUNT(*) FROM dim_customer").fetchone()[0]
        new, changed, _ = apply_snapshot(
            self.conn, DATA / "customers_day2.csv", "2026-12-11")
        self.assertEqual((new, changed), (0, 0))
        after = self.conn.execute(
            "SELECT COUNT(*) FROM dim_customer").fetchone()[0]
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
