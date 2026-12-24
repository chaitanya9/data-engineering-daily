import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from schema_check import check, is_compatible, load

OLD = {
    "order_id": {"type": "long", "nullable": False},
    "customer_id": {"type": "int", "nullable": False},
    "amount": {"type": "double", "nullable": True},
}


class TestSchemaCheck(unittest.TestCase):
    def test_same_schema_is_compatible(self):
        self.assertTrue(is_compatible(OLD, dict(OLD)))
        self.assertEqual(check(OLD, dict(OLD)), [])

    def test_adding_nullable_column_is_ok(self):
        new = dict(OLD, discount_code={"type": "string", "nullable": True})
        self.assertTrue(is_compatible(OLD, new))

    def test_adding_non_nullable_column_breaks(self):
        new = dict(OLD, discount_code={"type": "string", "nullable": False})
        self.assertFalse(is_compatible(OLD, new))

    def test_dropping_a_column_breaks(self):
        new = {k: v for k, v in OLD.items() if k != "amount"}
        self.assertFalse(is_compatible(OLD, new))

    def test_widening_is_ok_but_narrowing_breaks(self):
        wider = dict(OLD, customer_id={"type": "long", "nullable": False})
        self.assertTrue(is_compatible(OLD, wider))

        narrower = dict(OLD, order_id={"type": "int", "nullable": False})
        self.assertFalse(is_compatible(OLD, narrower))

    def test_making_a_column_not_nullable_breaks(self):
        new = dict(OLD, amount={"type": "double", "nullable": False})
        self.assertFalse(is_compatible(OLD, new))

    def test_sample_files_are_compatible(self):
        data = os.path.join(os.path.dirname(__file__), "..", "data")
        old = load(os.path.join(data, "old_schema.json"))
        new = load(os.path.join(data, "new_schema.json"))
        self.assertTrue(is_compatible(old, new))


if __name__ == "__main__":
    unittest.main()
