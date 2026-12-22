import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from watermark import load_events, process

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "events.csv")


def ev(event_id, time, event_type="click"):
    return {"event_id": event_id, "event_time": time,
            "event_type": event_type, "user_id": "u1"}


class TestWatermark(unittest.TestCase):
    def test_out_of_order_within_lateness_is_counted(self):
        counts, late, _ = process([
            ev("a", "2026-12-21 09:15"),
            ev("b", "2026-12-21 09:08"),
        ])
        self.assertEqual(counts[("2026-12-21 09:00", "click")], 2)
        self.assertEqual(late, [])

    def test_event_older_than_watermark_goes_late(self):
        counts, late, _ = process([
            ev("a", "2026-12-21 10:20"),
            ev("b", "2026-12-21 09:30"),
        ])
        self.assertEqual([e["event_id"] for e in late], ["b"])
        self.assertNotIn(("2026-12-21 09:00", "click"), counts)

    def test_duplicate_event_id_counted_once(self):
        counts, _, duplicates = process([
            ev("a", "2026-12-21 09:05", "purchase"),
            ev("a", "2026-12-21 09:05", "purchase"),
        ])
        self.assertEqual(counts[("2026-12-21 09:00", "purchase")], 1)
        self.assertEqual(len(duplicates), 1)

    def test_windows_split_by_hour_and_type(self):
        counts, _, _ = process([
            ev("a", "2026-12-21 09:59", "click"),
            ev("b", "2026-12-21 10:01", "click"),
            ev("c", "2026-12-21 10:02", "purchase"),
        ])
        self.assertEqual(counts[("2026-12-21 09:00", "click")], 1)
        self.assertEqual(counts[("2026-12-21 10:00", "click")], 1)
        self.assertEqual(counts[("2026-12-21 10:00", "purchase")], 1)

    def test_sample_file(self):
        counts, late, duplicates = process(load_events(DATA))
        self.assertEqual(counts[("2026-12-21 09:00", "click")], 2)
        self.assertEqual(counts[("2026-12-21 09:00", "purchase")], 2)
        self.assertEqual(counts[("2026-12-21 10:00", "click")], 2)
        self.assertEqual(counts[("2026-12-21 10:00", "purchase")], 1)
        self.assertEqual([e["event_id"] for e in late], ["e7"])
        self.assertEqual(len(duplicates), 1)


if __name__ == "__main__":
    unittest.main()
