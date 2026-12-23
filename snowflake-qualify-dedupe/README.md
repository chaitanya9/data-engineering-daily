# Snowflake QUALIFY dedupe practice

I built this to practice a Snowflake pattern I keep seeing in job
postings: keep only the latest row per customer using `QUALIFY` with
`ROW_NUMBER()`. I do not have a Snowflake account, so I wrote the
Snowflake SQL in `sql/snowflake_qualify.sql` and ran the same logic in
sqlite to check it works. Sqlite has no `QUALIFY`, so there the window
function goes in a subquery and I filter on `rn = 1` outside. That
difference is the whole point of the exercise.

The data is made up practice data: 8 customer updates for 4 customers,
with older updates mixed in and one case where two updates for the same
customer have the exact same timestamp.

## How to run

```
python3 src/dedupe_latest.py
python3 -m unittest discover -s tests -v
```

## What I learned

- `QUALIFY` is just shorthand. It filters on the window function result
  in the same query, so I do not need to wrap everything in a subquery
  the way I do in sqlite or Postgres.
- The tie-breaker matters more than the syntax. Two updates can share
  the same `updated_at`, and without a second sort key like
  `update_id DESC` the row I keep is whichever the database happens to
  return first. That kind of bug shows up as data changing between runs.
- Counting the dropped rows is worth doing. If a dedupe suddenly drops
  far more rows than usual, the source probably sent duplicates, and I
  would rather see that number than find out later.

## Files

- `sql/snowflake_qualify.sql` - the Snowflake version, not run on Snowflake
- `src/dedupe_latest.py` - same logic in sqlite so I can test it
- `data/customer_updates.csv` - made up customer updates
- `tests/test_dedupe.py` - tests for latest wins, tie-breaker, empty input
