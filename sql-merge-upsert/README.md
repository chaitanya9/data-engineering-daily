# SQL merge / upsert practice

I built this to practice the merge pattern I see in a lot of data engineer job posts, especially Snowflake and dbt incremental models. I do not have Snowflake in production, so I wrote the same idea in plain SQL with SQLite, which runs anywhere with Python.

The job is small:

- `orders` is the target table.
- `orders_staging` is one new batch, loaded from a CSV file.
- Rows with a new `order_id` get inserted.
- Rows where the status or amount changed get updated.
- Rows that are exactly the same are left alone.

That last part is the point for me. If I run the same batch twice, the second run should change nothing. That is what people mean by an idempotent load, and it is easy to get wrong if I just insert everything again.

The sample orders in `data/` are made up practice data, not real orders.

## How to run

```bash
python3 src/merge_orders.py
python3 -m unittest discover -s tests -v
```

The first command loads `data/orders_batch_1.csv`, then `data/orders_batch_2.csv`, and prints how many rows were inserted, updated, and skipped in each batch.

## What I learned

- Checking "did anything actually change" before updating keeps `updated_at` honest. If I update every matched row, I lose the signal of when a row really changed.
- The dedupe step matters before the merge. If the staging batch has the same `order_id` twice, I keep the row with the latest `updated_at` and drop the older copy.
- In Snowflake this would be one `MERGE INTO` statement. In dbt it is close to an incremental model with `unique_key='order_id'`. The SQL dialect changes, the idea is the same.

## Files

- `src/merge_orders.py` - table setup, CSV load, dedupe, and merge logic
- `data/orders_batch_1.csv` - first practice batch
- `data/orders_batch_2.csv` - second batch with one update, one new order, one duplicate, and one unchanged row
- `tests/test_merge.py` - tests for insert, update, skip, dedupe, and running a batch twice
