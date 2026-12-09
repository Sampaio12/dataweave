import unittest

from dataweave.schema import validate
from dataweave.table import Table

SCHEMA = {
    "columns": {
        "id": {"type": "int", "required": True, "unique": True, "min": 1},
        "email": {"type": "string", "required": True,
                  "pattern": r"^[^@\s]+@[^@\s]+\.[^@\s]+$"},
        "plan": {"type": "string", "enum": ["free", "pro"]},
        "signup": {"type": "date"},
    }
}


class SchemaTest(unittest.TestCase):
    def test_valid_table_passes(self):
        table = Table.from_rows(
            [{"id": 1, "email": "a@b.com", "plan": "pro", "signup": "2024-01-01"}]
        )
        self.assertTrue(validate(table, SCHEMA).ok)

    def test_collects_multiple_issue_kinds(self):
        table = Table.from_rows(
            [
                {"id": 1, "email": "a@b.com", "plan": "pro", "signup": "2024-01-01"},
                {"id": 1, "email": "not-an-email", "plan": "gold",
                 "signup": "31/12/2024"},
                {"id": 0, "email": None, "plan": "free", "signup": None},
            ]
        )
        report = validate(table, SCHEMA)
        self.assertFalse(report.ok)
        rules = {issue.rule for issue in report.issues}
        self.assertIn("unique", rules)      # duplicated id
        self.assertIn("pattern", rules)     # bad email
        self.assertIn("enum", rules)        # plan gold
        self.assertIn("type", rules)        # bad date format
        self.assertIn("min", rules)         # id 0
        self.assertIn("required", rules)    # email None

    def test_wrong_type_reported(self):
        table = Table.from_rows(
            [{"id": "one", "email": "a@b.com", "plan": "pro", "signup": None}]
        )
        report = validate(table, SCHEMA)
        self.assertEqual(report.issues[0].rule, "type")

    def test_missing_required_column(self):
        table = Table.from_rows([{"email": "a@b.com"}])
        report = validate(table, SCHEMA)
        self.assertIn("missing_column", {i.rule for i in report.issues})

    def test_extra_column_flagged_when_disallowed(self):
        schema = dict(SCHEMA, allow_extra_columns=False)
        table = Table.from_rows(
            [{"id": 1, "email": "a@b.com", "plan": "pro",
              "signup": "2024-01-01", "junk": 1}]
        )
        report = validate(table, schema)
        self.assertIn("extra_column", {i.rule for i in report.issues})


if __name__ == "__main__":
    unittest.main()
