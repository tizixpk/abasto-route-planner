"""Independent optimality oracle and CLI integration checks."""

import contextlib
import io
import itertools
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from abasto_routes import __version__, solve
from abasto_routes.__main__ import main

ROOT = Path(__file__).resolve().parents[1]


class RegressionTests(unittest.TestCase):
    def test_exact_solver_against_brute_force(self):
        rng = random.Random(2605)
        for case in range(60):
            producers = {p: rng.randint(1, 9) for p in "ABCD"}
            capacity = rng.randint(9, 20)
            fixed, variable = rng.randint(0, 20), rng.randint(0, 8)
            routes = [
                {"id": p, "producers": [p], "km": rng.randint(1, 30), "eligible": True}
                for p in producers
            ]
            for ps in itertools.combinations(producers, 2):
                routes.append(
                    {
                        "id": "".join(ps),
                        "producers": list(ps),
                        "km": rng.randint(1, 50),
                        "eligible": rng.choice([True, True, False]),
                        "extra_cost": rng.randint(0, 15),
                    }
                )
            data = dict(
                producers=producers,
                capacity_kg=capacity,
                cost_per_km=variable,
                cost_per_trip=fixed,
                routes=routes,
            )
            best = None
            for bits in range(1, 1 << len(routes)):
                used = set()
                cost = distance = 0
                ids = []
                for i, r in enumerate(routes):
                    if not bits & (1 << i):
                        continue
                    ps = set(r["producers"])
                    if used & ps or not r["eligible"] or sum(producers[p] for p in ps) > capacity:
                        break
                    used |= ps
                    distance += r["km"]
                    cost += fixed + variable * r["km"] + r.get("extra_cost", 0)
                    ids.append(r["id"])
                else:
                    if used == set(producers):
                        candidate = (cost, distance, tuple(sorted(ids)))
                        if best is None or candidate < best:
                            best = candidate
            with self.subTest(case=case):
                result = solve(data)
                self.assertEqual(
                    (result["cost"], result["km"], tuple(r["id"] for r in result["routes"])), best
                )
                self.assertEqual(result["kg"], sum(producers.values()))

    def test_version_without_a_scenario(self):
        output = io.StringIO()
        with (
            patch.object(sys, "argv", ["abasto-routes", "--version"]),
            contextlib.redirect_stdout(output),
        ):
            with self.assertRaises(SystemExit) as version:
                main()
        self.assertEqual(version.exception.code, 0)
        self.assertEqual(output.getvalue().strip(), f"abasto-routes {__version__}")

    def test_cli_valid_example(self):
        r = subprocess.run(
            [sys.executable, "-m", "abasto_routes", "examples/abasto.json"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["optimized"]["cost"], 990)

    def test_cli_invalid_json(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.json"
            path.write_text("{bad", encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-m", "abasto_routes", str(path)],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
        self.assertEqual(r.returncode, 2)
        self.assertTrue(r.stderr.startswith("Error:"))
        self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
