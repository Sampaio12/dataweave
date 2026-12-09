import tempfile
import unittest
from pathlib import Path

from dataweave.cli import main
from dataweave.profiler import profile
from dataweave.report import render_html
from dataweave.table import Table


class ProfilerTest(unittest.TestCase):
    def test_profile_numbers(self):
        table = Table.from_rows(
            [{"age": 10}, {"age": 20}, {"age": None}, {"age": 20}]
        )
        data = profile(table)
        col = data["column_profiles"]["age"]
        self.assertEqual(col["type"], "int")
        self.assertEqual(col["missing"], 1)
        self.assertEqual(col["missing_pct"], 25.0)
        self.assertEqual(col["mean"], 16.6667)
        self.assertEqual(col["unique"], 2)
        self.assertEqual(data["duplicate_rows"], 1)

    def test_html_report_escapes_and_renders(self):
        table = Table.from_rows([{"name": "<script>x</script>"}])
        html = render_html(profile(table))
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("DataWeave Profile", html)


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / "in.csv").write_text(
            "id,name\n1, Ana \n2,Bruno\n2,Bruno\n", encoding="utf-8"
        )
        (self.dir / "pipe.json").write_text(
            '[{"op": "trim"}, {"op": "cast", "types": {"id": "int"}},'
            ' {"op": "dedupe"}]',
            encoding="utf-8",
        )
        (self.dir / "schema.json").write_text(
            '{"columns": {"id": {"type": "int", "unique": true,'
            ' "required": true}, "name": {"type": "string",'
            ' "required": true}}}',
            encoding="utf-8",
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_run_end_to_end(self):
        code = main(
            ["run", str(self.dir / "in.csv"),
             "--pipeline", str(self.dir / "pipe.json"),
             "--schema", str(self.dir / "schema.json"),
             "--out", str(self.dir / "out.csv"),
             "--report", str(self.dir / "report.json")]
        )
        self.assertEqual(code, 0)
        out = (self.dir / "out.csv").read_text(encoding="utf-8")
        self.assertIn("1,Ana", out)
        self.assertEqual(out.count("Bruno"), 1)

    def test_validate_exit_code(self):
        bad = self.dir / "bad.csv"
        bad.write_text("id,name\n1,Ana\n1,Bob\n", encoding="utf-8")
        code = main(
            ["validate", str(bad), "--schema", str(self.dir / "schema.json")]
        )
        self.assertEqual(code, 1)

    def test_profile_command(self):
        code = main(
            ["profile", str(self.dir / "in.csv"),
             "--html", str(self.dir / "p.html")]
        )
        self.assertEqual(code, 0)
        self.assertTrue((self.dir / "p.html").exists())

    def test_missing_file_is_error_code_2(self):
        code = main(["profile", str(self.dir / "nope.csv")])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
