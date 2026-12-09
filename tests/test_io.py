import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from dataweave.readers import read_table
from dataweave.table import Table
from dataweave.writers import write_table


class IoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.table = Table.from_rows(
            [{"id": 1, "name": "Ana", "score": 9.5},
             {"id": 2, "name": "Bruno", "score": None}]
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_csv_roundtrip(self):
        path = write_table(self.table, self.dir / "out.csv")
        back = read_table(path)
        self.assertEqual(back.columns, ["id", "name", "score"])
        self.assertEqual(back.rows[0]["name"], "Ana")
        self.assertIsNone(back.rows[1]["score"])  # empty cell -> None

    def test_json_roundtrip_keeps_types(self):
        path = write_table(self.table, self.dir / "out.json")
        back = read_table(path)
        self.assertEqual(back, self.table)

    def test_jsonl_roundtrip(self):
        path = write_table(self.table, self.dir / "out.jsonl")
        back = read_table(path)
        self.assertEqual(back, self.table)

    def test_sqlite_roundtrip(self):
        path = write_table(self.table, self.dir / "out.db", table_name="people")
        conn = sqlite3.connect(path)
        rows = conn.execute("SELECT id, name FROM people ORDER BY id").fetchall()
        conn.close()
        self.assertEqual(rows, [(1, "Ana"), (2, "Bruno")])

    def test_read_json_rejects_non_array(self):
        path = self.dir / "bad.json"
        path.write_text(json.dumps({"a": 1}), encoding="utf-8")
        with self.assertRaises(ValueError):
            read_table(path)

    def test_unsupported_extension(self):
        with self.assertRaises(ValueError):
            read_table(self.dir / "data.parquet")


if __name__ == "__main__":
    unittest.main()
