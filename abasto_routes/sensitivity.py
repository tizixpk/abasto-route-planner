"""Compare alternative cost and capacity assumptions without mutating input."""

from copy import deepcopy

from .planner import InfeasiblePlan, PlanError, compare, number


def sensitivity(data, scenarios):
    """Return baseline comparison and one result per named override.

    Invalid overrides raise PlanError. Infeasible alternatives return a reason
    without interrupting later comparisons. The baseline must be feasible.
    """
    baseline = compare(data)
    if not isinstance(scenarios, list):
        raise PlanError("Scenarios must be a list")
    seen = set()
    rows = []
    allowed = {"name", "capacity_kg", "cost_per_km", "cost_per_trip", "route_extra_costs"}
    for scenario in scenarios:
        if not isinstance(scenario, dict) or set(scenario) - allowed:
            raise PlanError("Invalid scenario or unknown override")
        name = scenario.get("name")
        if not isinstance(name, str) or not name.strip() or name in seen:
            raise PlanError("Scenario names must be unique and nonempty")
        seen.add(name)
        copy = deepcopy(data)
        for key in ("capacity_kg", "cost_per_km", "cost_per_trip"):
            if key in scenario:
                copy[key] = str(number(scenario[key], key))
        extras = scenario.get("route_extra_costs", {})
        if not isinstance(extras, dict):
            raise PlanError("route_extra_costs must be an object")
        known = {r["id"]: r for r in copy["routes"]}
        if set(extras) - set(known):
            raise PlanError("Unknown route ID in route_extra_costs")
        for rid, value in extras.items():
            known[rid]["extra_cost"] = str(number(value, rid))
        try:
            rows.append({"name": name, "status": "ok", "comparison": compare(copy)})
        except InfeasiblePlan as exc:
            rows.append({"name": name, "status": "infeasible", "reason": str(exc)})
    return {"baseline": baseline, "scenarios": rows}
