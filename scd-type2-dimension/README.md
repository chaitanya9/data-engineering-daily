# SCD Type 2 customer dimension

I built this to practice slowly changing dimensions. Interviewers ask
about SCD Type 2 a lot, and I wanted a small example I can walk through
without hand-waving.

The data is made up sample data: a customer snapshot on day 1 and
another one on day 2. In the second snapshot one customer moved city,
one changed segment, one stayed the same, and one is new.

How it works:

- `city` and `segment` are tracked columns. When one of them changes,
  the old row gets an `effective_to` date and `is_current = 0`, and a
  new current row is opened.
- `name` is not tracked, so a name fix just updates the current row
  (that part is Type 1). Picking which columns to track is the main
  design choice in a real dimension.
- `customer_as_of` answers "what was true for this customer on this
  date", which is the whole point of keeping the history. Reports for
  last month should show the city the customer lived in last month.

I used sqlite so it runs anywhere with no setup. In a warehouse the
same idea is a merge against the dimension table, comparing the
tracked columns.

Notes to myself:

- Dates here are day-level, with `effective_to` set to the day before
  the change. If changes can happen twice in one day, timestamps and
  a half-open range (`effective_from <= t < effective_to`) are safer.
- Re-applying the same snapshot adds no new rows, which matters when
  a daily job gets rerun.
- A customer who disappears from the snapshot is not handled here.
  In a real load I would ask whether that means deleted, and only
  then close the row.

How to run:

```
python3 src/scd2.py
python3 -m unittest discover -s tests -v
```
