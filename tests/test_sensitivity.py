import json
import unittest
from copy import deepcopy
from pathlib import Path

from abasto_routes import PlanError, sensitivity


class SensitivityTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(
            (Path(__file__).resolve().parents[1] / "examples/abasto.json").read_text()
        )

    def test_fuel_and_fees(self):
        r = sensitivity(
            self.data,
            [
                {"name": "fuel", "cost_per_km": 15},
                {"name": "fees", "route_extra_costs": {"AB": 175, "CD": 175}},
            ],
        )
        self.assertEqual(r["scenarios"][0]["comparison"]["optimized"]["cost"], 1385)
        self.assertEqual(r["scenarios"][1]["comparison"]["optimized"]["cost"], 1340)
        self.assertEqual(r["baseline"]["optimized"]["cost"], 990)

    def test_capacity(self):
        rows = sensitivity(
            self.data, [{"name": "small", "capacity_kg": 900}, {"name": "tiny", "capacity_kg": 100}]
        )["scenarios"]
        self.assertEqual(rows[0]["comparison"]["optimized"]["trips"], 4)
        self.assertEqual(rows[1]["status"], "infeasible")

    def test_input_unchanged(self):
        original = deepcopy(self.data)
        sensitivity(self.data, [{"name": "fees", "route_extra_costs": {"AB": 20}}])
        self.assertEqual(self.data, original)

    def test_invalid_override(self):
        with self.assertRaises(PlanError):
            sensitivity(self.data, [{"name": "bad", "route_extra_costs": {"unknown": 1}}])

    def test_invalid_scenario_containers_and_unknown_fields(self):
        for invalid in (
            {"name": "a"},
            [None],
            [{"name": "a", "unknown": 1}],
            [{"name": "b", "route_extra_costs": []}],
        ):
            with self.subTest(invalid=invalid), self.assertRaises(PlanError):
                sensitivity(self.data, invalid)

    def test_duplicate_name(self):
        with self.assertRaises(PlanError):
            sensitivity(self.data, [{"name": "same"}, {"name": "same"}])


if __name__ == "__main__":
    unittest.main()
