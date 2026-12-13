"""End-to-end checks for interchangeable scenario formats and useful errors."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from abasto_routes import PlanError, compare, load_scenario, solve

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "examples" / "csv"
JSON = ROOT / "examples" / "abasto.json"


def cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "abasto_routes", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


class InputTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = shutil.copytree(CSV, Path(temp.name) / "tables")

    def write(self, name, text):
        path = self.folder / name
        path.write_text(text, encoding="utf-8")
        return path

    def assert_error(self, args, message):
        result = cli(*args)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.startswith("Error:"))
        self.assertIn(message, result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_blank_lines_are_ignored(self):
        self.write("settings.csv", "capacity_kg,cost_per_km,cost_per_trip\n\n1200,10,100\n\n")
        self.assertEqual(compare(load_scenario(self.folder)), compare(load_scenario(JSON)))

    def test_examples_match_in_all_modes(self):
        for options in ([], ["--optimize-only"], ["--sensitivity", "examples/sensitivity.json"]):
            with self.subTest(options=options):
                csv_result, json_result = cli(CSV, *options), cli(JSON, *options)
                for result in (csv_result, json_result):
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stderr, "")
                self.assertEqual(json.loads(csv_result.stdout), json.loads(json_result.stdout))

    def test_spreadsheet_quoting_unicode_bom_and_reordered_headers(self):
        self.write("producers.csv", '\ufeffkg,id\n0.1,"Sur, 1"\n\n0.2, Ñ \n')
        self.write("routes.csv", 'eligible,producers,id,km\nTRUE,"Sur, 1 | Ñ",001,2.3\n')
        self.write("settings.csv", "cost_per_trip,cost_per_km,capacity_kg\n0,1,0.30\n")
        data = load_scenario(str(self.folder))
        self.assertEqual(data["producers"]["Ñ"], Decimal("0.2"))
        result = solve(data)
        self.assertEqual(result["routes"][0]["id"], "001")
        self.assertEqual(result["kg"], 0.3)
        self.assertEqual(result["cost"], 2.3)

    def test_eligibility_and_optional_fees(self):
        self.write(
            "routes.csv",
            "id,producers,km,eligible,extra_cost\n"
            "a,A|B,1,FALSE,\nb,A|B,1,true,3.75\nc,C|D,1,true,\n",
        )
        result = solve(load_scenario(self.folder))
        self.assertEqual(result["cost"], 223.75)
        self.assertEqual(result["excluded_routes"], [{"id": "a", "reason": "not eligible"}])

    def test_headers_width_and_bad_rows(self):
        cases = [
            ("settings.csv", "cost_per_km,cost_per_trip\n1,2", "1: expected unique"),
            (
                "settings.csv",
                "capacity_kg,cost_per_km,cost_per_trip\n1,2,3\n1,2,3",
                "3: expected only",
            ),
            ("settings.csv", "capacity_kg,cost_per_km,cost_per_trip\n0,2,3", "2: capacity_kg"),
            ("producers.csv", "id,kg,kg\nA,1,2", "1: expected unique"),
            ("producers.csv", "id,kg,other\nA,1,2", "1: expected unique"),
            ("producers.csv", "id,kg\n", "expected at least"),
            ("producers.csv", "id,kg\nA,1\n A ,2", "3: producer IDs"),
            ("producers.csv", "id,kg\nA|B,2", "2: producer IDs"),
            ("producers.csv", "id,kg\nA,0", "2: kg must be positive"),
            ("producers.csv", "id,kg\nA,1,2", "2: expected 2 fields"),
            ("producers.csv", "id,kg\nA", "2: expected 2 fields"),
            ("producers.csv", 'id,kg\n"A,1', "2:"),
            ("producers.csv", "id,kg\n" + "".join(f"{i},1\n" for i in range(21)), "22: at most"),
            ("routes.csv", "id,producers,km,eligble\na,A,1,true", "optional: extra_cost"),
            ("routes.csv", "id,producers,km,eligible\na,A,1,true\na,B,2,true", "3: duplicate"),
            ("routes.csv", "id,producers,km,eligible\na,A|A,1,true", "2: repeated producer"),
            ("routes.csv", "id,producers,km,eligible\na,Z,1,false", "2: unknown producer"),
            ("routes.csv", "id,producers,km,eligible\na,A,2,yes", "2: eligible"),
            ("routes.csv", "id,producers,km,eligible\na,A,,true", "2: missing km"),
            ("routes.csv", "id,producers,km,eligible\na,A,NaN,true", "2: km must"),
        ]
        for name, text, reason in cases:
            with self.subTest(name=name, text=text):
                original = (CSV / name).read_text()
                self.write(name, text)
                with self.assertRaises(PlanError) as error:
                    load_scenario(self.folder)
                self.assertIn(
                    f"{name}:{reason}" if reason[0].isdigit() else reason, str(error.exception)
                )
                self.write(name, original)

    def test_missing_csv_and_invalid_encoding(self):
        path = self.folder / "routes.csv"
        path.unlink()
        self.assert_error([self.folder], "routes.csv")
        path.write_bytes(b"id,km\n\xff")
        self.assert_error([self.folder], "routes.csv")

    def test_nested_duplicate_keys_and_nonfinite_values(self):
        path = self.write("bad.json", '{"producers":{"A":20,"A":1}}')
        self.assert_error([path], "Duplicate JSON key 'A'")
        self.write("bad.json", '[{"name":"a","route_extra_costs":{"AB":2,"AB":1}}]')
        self.assert_error([JSON, "--sensitivity", path], "Duplicate JSON key 'AB'")
        for text in ('{"cost": NaN}', '{"cost": Infinity}', '{"cost": -Infinity}', "[]"):
            with self.subTest(text=text), self.assertRaises(PlanError):
                load_scenario(self.write("bad.json", text))

    def test_precision_changes_the_selected_plan(self):
        # Converting to a binary float first would round the limit up to 1000.
        text = JSON.read_text().replace("1200", "999.9999999999999999")
        path = self.write("decimal.json", "\ufeff" + text)
        self.assertEqual(compare(load_scenario(path))["optimized"]["trips"], 4)

    def test_cli_range_and_infeasible_errors(self):
        path = self.write("bad.json", JSON.read_text().replace("1200", "1e400"))
        self.assert_error([path], "numeric range")
        self.write("bad.json", JSON.read_text().replace("1200", "10"))
        self.assert_error([path], "within capacity for A, B, C, D")
