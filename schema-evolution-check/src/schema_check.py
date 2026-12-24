"""Check if a new table schema can replace the old one safely.

I wrote this to practice the schema evolution rules I keep reading about
for Delta and Iceberg tables. The idea is simple: some changes are safe
for old readers, some will break them.

Safe:
- adding a nullable column
- widening a type, like int to long
- making a column nullable

Breaking:
- dropping a column
- adding a column that is not nullable (old rows have no value for it)
- narrowing or changing a type, like long to int or string to int
- making a nullable column not nullable

A rename shows up here as a drop plus an add, so it counts as breaking.
In a real lakehouse table a rename can be safe because columns are
tracked by id, not by name. That part I only read about, so I left it
out of this code.
"""

import json
import sys

# type changes that do not lose data
WIDENING = {
    ("int", "long"),
    ("int", "double"),
    ("long", "double"),
    ("float", "double"),
}


def check(old, new):
    """Return a list of (level, message). Level is 'ok' or 'breaking'."""
    results = []

    for name in old:
        if name not in new:
            results.append(("breaking", f"dropped column: {name}"))

    for name, col in new.items():
        if name not in old:
            if col.get("nullable", True):
                results.append(("ok", f"added nullable column: {name}"))
            else:
                results.append(
                    ("breaking", f"added non-nullable column: {name}")
                )
            continue

        old_col = old[name]
        if old_col["type"] != col["type"]:
            if (old_col["type"], col["type"]) in WIDENING:
                results.append(
                    ("ok", f"widened {name}: {old_col['type']} to {col['type']}")
                )
            else:
                results.append(
                    (
                        "breaking",
                        f"type change {name}: {old_col['type']} to {col['type']}",
                    )
                )

        if old_col.get("nullable", True) and not col.get("nullable", True):
            results.append(("breaking", f"{name} is no longer nullable"))
        elif not old_col.get("nullable", True) and col.get("nullable", True):
            results.append(("ok", f"{name} is now nullable"))

    return results


def is_compatible(old, new):
    return all(level == "ok" for level, _ in check(old, new))


def load(path):
    with open(path) as f:
        return json.load(f)


if __name__ == "__main__":
    old = load(sys.argv[1])
    new = load(sys.argv[2])
    for level, message in check(old, new):
        print(f"{level}: {message}")
    print("compatible" if is_compatible(old, new) else "not compatible")
