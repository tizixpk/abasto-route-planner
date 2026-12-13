import json
import unittest
from pathlib import Path

from abasto_routes import PlanError, compare, solve


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(
            (Path(__file__).resolve().parents[1] / "examples/abasto.json").read_text()
        )

    def test_classroom_case(self):
        r = compare(self.data)
        self.assertEqual(r["individual"]["km"], 128)
        self.assertEqual(r["optimized"]["km"], 79)
        self.assertEqual(r["individual"]["cost"], 1680)
        self.assertEqual(r["optimized"]["cost"], 990)
        self.assertEqual(r["optimized"]["kg"], 2000)
        self.assertAlmostEqual(r["savings"]["cost"]["percent"], 41.0714)

    def test_capacity(self):
        self.data["capacity_kg"] = 900
        self.assertEqual(solve(self.data)["trips"], 4)

    def test_ineligible(self):
        self.data["routes"][-1]["eligible"] = False
        self.assertEqual(solve(self.data)["trips"], 3)

    def test_extra_cost(self):
        self.data["routes"][-1]["extra_cost"] = 1000
        self.assertEqual(solve(self.data)["trips"], 3)

    def test_exact_cover(self):
        self.data["routes"].append({"id": "BC", "producers": ["B", "C"], "km": 1, "eligible": True})
        r = solve(self.data)
        self.assertEqual(sorted(p for trip in r["routes"] for p in trip["producers"]), list("ABCD"))
        self.assertEqual([x["id"] for x in r["routes"]], ["A", "BC", "D"])

    def test_infeasible(self):
        self.data["capacity_kg"] = 100
        with self.assertRaises(PlanError):
            solve(self.data)

    def test_invalid(self):
        self.data["routes"][0]["km"] = -1
        with self.assertRaises(PlanError):
            solve(self.data)

    def test_invalid_scenario_structure(self):
        for invalid in (
            None,
            {**self.data, "producers": {" ": 1}},
            {**self.data, "producers": {"A": 0}},
            {**self.data, "routes": []},
            {**self.data, "routes": [None]},
            {**self.data, "routes": self.data["routes"] * 2},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(PlanError):
                solve(invalid)

    def test_reject_invalid_producers_and_ambiguous_eligibility(self):
        for update in (
            {"producers": []},
            {"producers": ["A", "A"]},
            {"producers": ["Z"]},
            {"eligible": "false"},
            {"eligible": 1},
        ):
            data = {**self.data, "routes": [{**self.data["routes"][0], **update}]}
            with (
                self.subTest(update=update),
                self.assertRaisesRegex(PlanError, "producer list|boolean"),
            ):
                solve(data)

    def test_zero_baseline(self):
        self.data["cost_per_km"] = self.data["cost_per_trip"] = 0
        self.assertIsNone(compare(self.data)["savings"]["cost"]["percent"])


if __name__ == "__main__":
    unittest.main()
