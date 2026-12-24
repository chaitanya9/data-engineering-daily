# Schema evolution check

I built this to practice schema evolution rules. When a source table
changes, I want to know if the change is safe for the jobs already
reading it, or if it will break them.

The check compares an old schema with a new one. Both are small JSON
files I made up for practice, in `data/`.

Safe changes:
- adding a nullable column
- widening a type, like int to long
- making a column nullable

Breaking changes:
- dropping a column
- adding a column that is not nullable
- narrowing a type, or changing it to a different kind
- making a nullable column not nullable

Notes for myself:
- A rename looks like a drop plus an add here, so my code calls it
  breaking. In Delta and Iceberg, columns are tracked by id, so a
  rename can be safe there. I have only read about that part.
- This is the same kind of check a data contract would run before a
  pipeline accepts a new schema.

How to run:

```
python3 src/schema_check.py data/old_schema.json data/new_schema.json
python3 -m unittest discover -s tests -v
```
