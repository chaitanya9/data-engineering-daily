"""Watermark and late-event practice, in plain Python.

I do not run Kafka for this. I wrote the small version of the idea:
events arrive out of order, a watermark says how far event time has
moved, and anything older than the watermark goes to a late list
instead of changing a window I already counted.
"""

import csv
import os
from collections import Counter
from datetime import datetime, timedelta

ALLOWED_LATENESS = timedelta(minutes=10)


def parse_time(text):
    return datetime.strptime(text, "%Y-%m-%d %H:%M")


def process(events, allowed_lateness=ALLOWED_LATENESS):
    """Count events per hour window. Return (counts, late, duplicates)."""
    counts = Counter()
    late = []
    duplicates = []
    seen_ids = set()
    max_seen = None

    for event in events:
        event_id = event["event_id"]
        if event_id in seen_ids:
            duplicates.append(event)
            continue
        seen_ids.add(event_id)

        event_time = parse_time(event["event_time"])
        if max_seen is None or event_time > max_seen:
            max_seen = event_time
        watermark = max_seen - allowed_lateness

        if event_time < watermark:
            late.append(event)
            continue

        window = event_time.replace(minute=0)
        counts[(window.strftime("%Y-%m-%d %H:00"), event["event_type"])] += 1

    return counts, late, duplicates


def load_events(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "..", "data", "events.csv")
    counts, late, duplicates = process(load_events(path))

    print("Window counts:")
    for (window, event_type), n in sorted(counts.items()):
        print(f"  {window}  {event_type}: {n}")
    print(f"Late events sent aside: {len(late)}")
    for event in late:
        print(f"  {event['event_id']} at {event['event_time']}")
    print(f"Duplicate event_ids dropped: {len(duplicates)}")


if __name__ == "__main__":
    main()
