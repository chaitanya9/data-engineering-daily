# dbt-style incremental model and tests

I built this to practice how dbt incremental models work. I have not
used dbt in production, so I wrote the same pattern by hand in sqlite
to understand what dbt is doing under the hood before I claim any of
it in an interview.

The data is made up sample data: orders on day 1, then a day 2 batch
where one order changed status, one did not change at all, and one new
order shows up twice.

How it works:

- The target table `fct_orders` keeps a watermark, the max
  `updated_at` already loaded. Each run only reads source rows newer
  than that. That is the `is_incremental()` filter in dbt.
- Duplicates inside one batch are deduped with `row_number()`, keeping
  the latest row per `order_id`.
- Rows merge on `order_id` as the unique key: existing orders update,
  new orders insert. Re-running the same batch merges 0 rows, so a
  rerun after a failure is safe.
- The three test helpers copy dbt's generic tests: `unique`,
  `not_null`, and `accepted_values`. Each returns a count of failing
  rows, and 0 means pass, same as dbt.

Notes to myself:

- The watermark filter uses `>` not `>=`. A late row with an
  `updated_at` exactly equal to the watermark would be missed. Real
  dbt projects often look back a few days and let the merge sort it
  out, trading a bit of extra scanning for safety.
- If a source row can be deleted, this pattern never sees it. That
  needs a delete flag or a full-refresh reconciliation.
- In real dbt this would be a model with
  `materialized='incremental'` and `unique_key='order_id'`, plus the
  tests declared in a schema yml file.

How to run:

```
python3 src/incremental_model.py
python3 -m unittest discover -s tests -v
```
