import unittest

from dataweave.table import Table
from dataweave.transforms import parse_filter, run_pipeline


class FilterParseTest(unittest.TestCase):
    def test_parse_variants(self):
        self.assertEqual(parse_filter("age >= 18"), ("age", ">=", 18))
        self.assertEqual(parse_filter("plan != 'enterprise'"),
                         ("plan", "!=", "enterprise"))
        self.assertEqual(parse_filter("price < 9.5"), ("price", "<", 9.5))
        self.assertEqual(parse_filter("name contains 'silva'"),
                         ("name", "contains", "silva"))

    def test_parse_rejects_garbage(self):
        with self.assertRaises(ValueError):
            parse_filter("age is old")


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.table = Table.from_rows(
            [
                {"id": "1", "name": "  Ana Souza ", "plan": "pro", "city": None},
                {"id": "2", "name": "Bruno Lima", "plan": "free", "city": "Recife"},
                {"id": "2", "name": "Bruno Lima", "plan": "free", "city": "Recife"},
                {"id": "3", "name": "Carla", "plan": "enterprise", "city": None},
            ]
        )

    def test_full_pipeline(self):
        steps = [
            {"op": "trim"},
            {"op": "cast", "types": {"id": "int"}},
            {"op": "dedupe", "on": ["id"]},
            {"op": "filter", "where": "plan != 'enterprise'"},
            {"op": "fill_missing", "values": {"city": "unknown"}},
            {"op": "sort", "by": "id"},
        ]
        result, log = run_pipeline(self.table, steps)
        self.assertEqual(len(result), 2)
        self.assertEqual(result.rows[0]["name"], "Ana Souza")
        self.assertEqual(result.rows[0]["city"], "unknown")
        self.assertEqual(result.rows[0]["id"], 1)
        self.assertEqual(log[2]["rows_removed"], 1)  # dedupe

    def test_cast_failure_becomes_none_and_is_counted(self):
        table = Table.from_rows([{"n": "abc"}, {"n": "42"}])
        result, log = run_pipeline(table, [{"op": "cast", "types": {"n": "int"}}])
        self.assertEqual([r["n"] for r in result.rows], [None, 42])
        self.assertEqual(log[0]["cells_failed_to_cast"], 1)

    def test_case_and_drop_empty_rows(self):
        table = Table.from_rows([{"name": "ANA"}, {"name": None}, {"name": "bob"}])
        result, _ = run_pipeline(
            table,
            [{"op": "drop_empty_rows"}, {"op": "case", "mode": "lower"}],
        )
        self.assertEqual([r["name"] for r in result.rows], ["ana", "bob"])

    def test_dedupe_keep_last(self):
        table = Table.from_rows(
            [{"id": 1, "v": "old"}, {"id": 1, "v": "new"}]
        )
        result, _ = run_pipeline(
            table, [{"op": "dedupe", "on": ["id"], "keep": "last"}]
        )
        self.assertEqual(result.rows[0]["v"], "new")

    def test_unknown_op_raises(self):
        with self.assertRaises(ValueError):
            run_pipeline(self.table, [{"op": "explode"}])

    def test_filter_contains(self):
        table = Table.from_rows([{"name": "Ana Silva"}, {"name": "Bob"}])
        result, _ = run_pipeline(
            table, [{"op": "filter", "where": "name contains 'Silva'"}]
        )
        self.assertEqual(len(result), 1)


if __name__ == "__main__":
    unittest.main()
