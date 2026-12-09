import unittest

from dataweave.table import Table


class TableTest(unittest.TestCase):
    def setUp(self):
        self.table = Table.from_rows(
            [
                {"id": 1, "name": "Ana"},
                {"id": 2, "name": "Bruno", "extra": True},
            ]
        )

    def test_columns_union_in_order(self):
        self.assertEqual(self.table.columns, ["id", "name", "extra"])
        self.assertIsNone(self.table.rows[0]["extra"])

    def test_select_and_drop(self):
        self.assertEqual(self.table.select(["id"]).columns, ["id"])
        self.assertEqual(self.table.drop(["extra"]).columns, ["id", "name"])
        with self.assertRaises(KeyError):
            self.table.select(["nope"])

    def test_rename(self):
        renamed = self.table.rename({"name": "nome"})
        self.assertEqual(renamed.columns, ["id", "nome", "extra"])
        self.assertEqual(renamed.rows[0]["nome"], "Ana")
        with self.assertRaises(ValueError):
            self.table.rename({"name": "id"})

    def test_sort_none_last(self):
        table = Table.from_rows([{"v": 3}, {"v": None}, {"v": 1}])
        self.assertEqual([r["v"] for r in table.sort_by("v").rows], [1, 3, None])

    def test_add_column(self):
        bigger = self.table.add_column("age", [30, 40])
        self.assertEqual(bigger.column("age"), [30, 40])
        with self.assertRaises(ValueError):
            self.table.add_column("age", [1])


if __name__ == "__main__":
    unittest.main()
