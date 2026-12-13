"""Regression cases that always-feasible, single-route-per-set inputs miss."""

import unittest
from itertools import combinations

from abasto_routes import InfeasiblePlan, PlanError, compare, sensitivity, solve


def route(name, members, km=1, extra=0, eligible=True):
    return {
        "id": name,
        "producers": list(members),
        "km": km,
        "extra_cost": extra,
        "eligible": eligible,
    }


def scenario(producers, routes):
    return {
        "producers": dict.fromkeys(producers, 1),
        "capacity_kg": 20,
        "cost_per_km": 1,
        "cost_per_trip": 0,
        "routes": routes,
    }


class DecisionTests(unittest.TestCase):
    def test_shared_only_is_optimizable_without_a_baseline(self):
        data = scenario("BA", [route("pair", "AB")])
        self.assertEqual(solve(data)["trips"], 1)
        with self.assertRaisesRegex(InfeasiblePlan, "individual baseline.*A, B.*--optimize-only"):
            compare(data)

    def test_ineligible_and_overweight_are_not_coverage(self):
        data = scenario(
            "ABC", [route("A", "A"), route("B", "B", eligible=False), route("BC", "BC")]
        )
        data["capacity_kg"] = 1
        with self.assertRaisesRegex(InfeasiblePlan, "within capacity for B, C"):
            solve(data)

    def test_all_producers_covered_but_routes_conflict(self):
        data = scenario("ABC", [route("AB", "AB"), route("BC", "BC")])
        with self.assertRaisesRegex(InfeasiblePlan, "overlap"):
            solve(data)

    def test_sensitivity_reconsiders_alternatives_after_fees(self):
        data = scenario(
            "AB",
            [
                route("A", "A", 10),
                route("B", "B", 10),
                route("fast", "AB", 2),
                route("detour", "BA", 3),
            ],
        )
        rows = sensitivity(
            data,
            [
                {"name": "fee", "route_extra_costs": {"fast": 2}},
                {"name": "too small", "capacity_kg": 0.5},
                {"name": "original"},
            ],
        )["scenarios"]
        self.assertEqual(rows[0]["comparison"]["optimized"]["routes"][0]["id"], "detour")
        self.assertEqual(rows[1]["status"], "infeasible")
        self.assertEqual(rows[2]["comparison"]["optimized"]["routes"][0]["id"], "fast")

    def test_invalid_is_distinct_from_infeasible(self):
        data = scenario("A", [route("one", "A")])
        with self.assertRaisesRegex(PlanError, "positive"):
            sensitivity(data, [{"name": "zero", "capacity_kg": 0}])

    def test_decimal_savings_and_capacity(self):
        data = scenario("AB", [route("A", "A", 0.1), route("B", "B", 0.2), route("AB", "AB", 0.1)])
        data.update(producers={"A": 0.1, "B": 0.2}, capacity_kg=0.3)
        result = compare(data)
        self.assertEqual(result["savings"]["cost"], {"absolute": 0.2, "percent": 66.6667})
        self.assertEqual(result["optimized"]["trips"], 1)

    def test_small_load_is_not_rounded_away_at_capacity_limit(self):
        data = scenario("AB", [route("A", "A"), route("B", "B"), route("AB", "AB")])
        data.update(producers={"A": 1, "B": "1e-30"}, capacity_kg=1)
        result = solve(data)
        self.assertEqual(result["trips"], 2)
        self.assertEqual(result["excluded_routes"], [{"id": "AB", "reason": "capacity exceeded"}])

    def test_small_fee_cannot_turn_into_a_tie(self):
        data = scenario("A", [route("A", "A", 1, "1e-40"), route("Z", "A", 1)])
        self.assertEqual(solve(data)["routes"][0]["id"], "Z")

    def test_output_range_including_derived_values(self):
        for km in ("NaN", True, "-1", "1__0", "1e400", "1e-400", "1e307"):
            with self.subTest(km=km), self.assertRaises(PlanError):
                solve(scenario("A", [route("one", "A", km)]))

    def test_producer_limit_and_unaliased_exclusions(self):
        members = [str(i) for i in range(20)]
        data = scenario(members, [route(member, [member]) for member in members])
        data["routes"].append(route("skip", members, eligible=False))
        result = compare(data)
        self.assertEqual(result["optimized"]["trips"], 20)
        result["optimized"]["excluded_routes"][0]["id"] = "changed"
        self.assertEqual(result["individual"]["excluded_routes"][0]["id"], "skip")
        data["producers"]["one more"] = 1
        with self.assertRaisesRegex(PlanError, "1–20"):
            solve(data)

    def test_all_subsets_with_alternatives_ties_and_impossible_cases(self):
        # Independently enumerate every exact partition for every candidate
        # subset. Costs tie across different distances and across different IDs.
        pool = [
            route("A", "A"),
            route("B", "B"),
            route("C", "C"),
            route("AB", "AB", 2),
            route("alt", "BA", 1, 1),
            route("twin", "AB", 1, 1),
            route("BC", "BC", 1),
            route("all", "ABC", 2),
        ]
        for size in range(1, len(pool) + 1):
            for candidates in combinations(pool, size):
                best = None
                for n in range(1, 4):
                    for trips in combinations(candidates, n):
                        if sorted(p for r in trips for p in r["producers"]) != list("ABC"):
                            continue
                        distance = sum(r["km"] for r in trips)
                        cost = distance + sum(r["extra_cost"] for r in trips)
                        rank = (cost, distance, sorted(r["id"] for r in trips))
                        if best is None or rank < best:
                            best = rank
                with self.subTest(ids=[r["id"] for r in candidates]):
                    data = scenario("CBA", list(reversed(candidates)))
                    if best is None:
                        with self.assertRaises(InfeasiblePlan):
                            solve(data)
                    else:
                        actual = solve(data)
                        self.assertEqual(
                            (actual["cost"], actual["km"], [r["id"] for r in actual["routes"]]),
                            best,
                        )
