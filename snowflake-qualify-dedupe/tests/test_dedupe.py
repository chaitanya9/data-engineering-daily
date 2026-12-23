import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from dedupe_latest import dedupe_latest, load_rows


def row(update_id, customer_id, email, updated_at, city="Austin"):
    return {
        "update_id": update_id,
        "customer_id": customer_id,
        "email": email,
        "city": city,
        "updated_at": updated_at,
    }


class TestDedupeLatest(unittest.TestCase):
    def test_latest_update_wins(self):
        rows = [
            row(1, 101, "old@example.com", "2026-12-01 09:00:00"),
            row(2, 101, "new@example.com", "2026-12-05 09:00:00"),
        ]
        kept, dropped = dedupe_latest(rows)
        self.assertEqual([r["email"] for r in kept], ["new@example.com"])
        self.assertEqual(dropped, 1)

    def test_tie_on_time_uses_higher_update_id(self):
        rows = [
            row(6, 103, "first@example.com", "2026-12-03 11:00:00"),
            row(7, 103, "second@example.com", "2026-12-03 11:00:00"),
        ]
        kept, _ = dedupe_latest(rows)
        self.assertEqual(kept[0]["update_id"], 7)

    def test_one_row_per_customer(self):
        kept, dropped = dedupe_latest(load_rows())
        customer_ids = [r["customer_id"] for r in kept]
        self.assertEqual(customer_ids, [101, 102, 103, 104])
        self.assertEqual(dropped, 4)

    def test_sample_data_picks_expected_rows(self):
        kept, _ = dedupe_latest(load_rows())
        by_customer = {r["customer_id"]: r for r in kept}
        self.assertEqual(by_customer[101]["email"], "asha.new@example.com")
        self.assertEqual(by_customer[102]["city"], "Plano")
        self.assertEqual(by_customer[103]["email"], "cara.work@example.com")

    def test_empty_input(self):
        kept, dropped = dedupe_latest([])
        self.assertEqual(kept, [])
        self.assertEqual(dropped, 0)


if __name__ == "__main__":
    unittest.main()
