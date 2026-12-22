# Streaming watermark and late events practice

I built this to practice how streaming jobs handle events that arrive
out of order. This is plain Python, not Kafka or Spark. The idea is the
same one those tools use, just small enough to read in one sitting.

The job is small:

- Events come in with an `event_time`. They are not in time order.
- I keep the newest event time I have seen. The watermark is that time
  minus 10 minutes of allowed lateness.
- An event older than the watermark is late. It goes to a late list
  instead of changing an hour window I already counted.
- A repeated `event_id` is a duplicate and is counted only once.
- What is left gets counted per hour window and event type.

The events in `data/` are made up practice data, not real events.

## How to run

```
python3 src/watermark.py
python3 -m unittest discover -s tests -v
```

## What I learned

- The watermark is a trade-off. A longer allowed lateness catches more
  late events, but the window result is final later. There is no free
  choice here, it depends on how fresh the numbers need to be.
- Late events should go somewhere I can look at, not just disappear.
  In a real job I would write them to a side table and check how many
  there are. If that number grows, something upstream is slow.
- Dedupe by `event_id` has to happen before counting. A retry from a
  producer should not change the count.

## Files

- `src/watermark.py` - watermark, late list, dedupe, window counts
- `data/events.csv` - practice events, with one late event and one duplicate
- `tests/test_watermark.py` - tests for late, duplicate, and window cases
