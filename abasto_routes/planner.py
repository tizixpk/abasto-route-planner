"""Exact set partitioning over predefined candidate routes for small instances."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from functools import lru_cache
from math import isfinite, lcm
from operator import attrgetter


class PlanError(ValueError):
    """Invalid input or infeasible scenario."""


class InfeasiblePlan(PlanError):
    """The inputs are valid, but there is no assignment for the requested mode."""


@dataclass(frozen=True)
class Route:
    name: str
    mask: int
    producers: tuple[str, ...]
    kg: Fraction
    km: Fraction
    cost: Fraction


def _as_float(n: Decimal | Fraction, label: str) -> float:
    """Keep the public results finite and avoid silently reporting tiny loads as zero."""
    try:
        value = float(n)
    except OverflowError:
        raise PlanError(f"{label} is outside the supported numeric range") from None
    if not isfinite(value) or (value == 0 and n != 0):
        raise PlanError(f"{label} is outside the supported numeric range")
    return value


def number(value, label: str) -> Decimal:
    message = f"{label} must be a finite nonnegative number"
    text = str(value)
    try:
        n = Decimal(text)
    except InvalidOperation:
        raise PlanError(message) from None
    if not n.is_finite() or n < 0 or "_" in text:
        raise PlanError(message)
    _as_float(n, label)
    return n if n else Decimal(0)


def _exact(value, label: str) -> Fraction:
    # Decimal arithmetic rounds to the caller's current precision. Even adding
    # a very small load can decide feasibility, so compare exact rationals.
    return Fraction(number(value, label))


def prepare(data):
    if not isinstance(data, dict):
        raise PlanError("Input must be an object")
    producers = data.get("producers")
    if not isinstance(producers, dict) or not 1 <= len(producers) <= 20:
        raise PlanError("Provide 1–20 producers as an object of ID: kg")
    if any(not isinstance(p, str) or not p.strip() for p in producers):
        raise PlanError("Producer IDs must be nonempty strings")
    loads = {p: _exact(v, f"load {p}") for p, v in producers.items()}
    if any(v == 0 for v in loads.values()):
        raise PlanError("Each producer must have a positive load")
    bits = {p: 1 << i for i, p in enumerate(loads)}
    cap = _exact(data.get("capacity_kg"), "capacity_kg")
    variable = _exact(data.get("cost_per_km"), "cost_per_km")
    fixed = _exact(data.get("cost_per_trip"), "cost_per_trip")
    if cap == 0:
        raise PlanError("Capacity must be positive")
    items = data.get("routes")
    if not isinstance(items, list) or not items:
        raise PlanError("Provide a nonempty list of candidate routes")
    seen, routes, excluded = set(), [], []
    for item in items:
        if not isinstance(item, dict):
            raise PlanError("Each route must be an object")
        name, ps = item.get("id"), item.get("producers")
        if not isinstance(name, str) or not name.strip() or name in seen:
            raise PlanError("Route IDs must be unique nonempty strings")
        seen.add(name)
        if (
            not isinstance(ps, list)
            or not ps
            or any(not isinstance(p, str) or p not in loads for p in ps)
            or len(set(ps)) != len(ps)
        ):
            raise PlanError(f"Invalid producer list on {name}")
        km = _exact(item.get("km"), f"km on {name}")
        extra = _exact(item.get("extra_cost", 0), f"extra cost on {name}")
        if not isinstance(item.get("eligible"), bool):
            raise PlanError(f"Route {name} needs explicit boolean eligible")
        kg = sum(loads[p] for p in ps)
        if not item["eligible"] or kg > cap:
            reason = "not eligible" if not item["eligible"] else "capacity exceeded"
            excluded.append({"id": name, "reason": reason})
            continue
        mask = sum(bits[p] for p in ps)
        routes.append(Route(name, mask, tuple(ps), kg, km, fixed + km * variable + extra))
    return loads, routes, excluded


def choose(routes: list[Route], count: int) -> list[Route]:
    # Identical producer sets have identical feasible completions. Retain the
    # best alternative *after* applying this scenario's fees and exclusions.
    rank = attrgetter("cost", "km", "name")
    preferred = {}
    for route in routes:
        current = preferred.get(route.mask)
        if current is None or rank(route) < rank(current):
            preferred[route.mask] = route

    # One exact scale lets the exponential search add and compare integers.
    scale = lcm(*(n.denominator for r in preferred.values() for n in (r.cost, r.km)))
    by_bit = [[] for _ in range(count)]
    for route in preferred.values():
        entry = (route.mask, int(route.cost * scale), int(route.km * scale), route.name)
        for i in range(count):
            if route.mask & (1 << i):
                by_bit[i].append(entry)

    @lru_cache(None)
    def best(remaining):
        if not remaining:
            return 0, 0, ()
        i = (remaining & -remaining).bit_length() - 1
        answer = None
        for mask, cost, km, name in by_bit[i]:
            if mask & remaining != mask:
                continue
            tail = best(remaining ^ mask)
            if tail is None:
                continue
            candidate = (cost + tail[0], km + tail[1], tuple(sorted((name,) + tail[2])))
            if answer is None or candidate < answer:
                answer = candidate
        return answer

    result = best((1 << count) - 1)
    if result is None:
        raise InfeasiblePlan(
            "No feasible exact cover: candidate routes overlap. "
            "Add routes that can serve each producer exactly once."
        )
    ids = set(result[2])
    return sorted((r for r in preferred.values() if r.name in ids), key=lambda r: r.name)


def metrics(routes: list[Route]) -> dict:
    km = sum(r.km for r in routes)
    kg = sum(r.kg for r in routes)
    cost = sum(r.cost for r in routes)
    return {
        "trips": len(routes),
        "kg": _as_float(kg, "Total load"),
        "km": _as_float(km, "Total distance"),
        "cost": _as_float(cost, "Total cost"),
        "cost_per_kg": _as_float(cost / kg, "Cost per kg"),
        "km_per_tonne": _as_float(km * 1000 / kg, "Distance per tonne"),
        "routes": [
            {
                "id": r.name,
                "producers": list(r.producers),
                "kg": float(r.kg),
                "km": float(r.km),
                "cost": _as_float(r.cost, f"Cost on {r.name}"),
            }
            for r in routes
        ],
    }


def _select(loads, routes, individual):
    missing = loads.keys() - {p for route in routes for p in route.producers}
    if missing:
        names = ", ".join(sorted(missing))
        raise InfeasiblePlan(
            f"No feasible exact cover: no eligible route within capacity for {names}."
        )
    if individual:
        routes = [r for r in routes if len(r.producers) == 1]
        missing = loads.keys() - {r.producers[0] for r in routes}
        if missing:
            names = ", ".join(sorted(missing))
            raise InfeasiblePlan(
                f"No feasible individual baseline: missing single-producer routes for {names}. "
                "Try --optimize-only for shared routes."
            )
    return choose(routes, len(loads))


def solve(data, individual=False):
    """Select the cheapest exact cover, optionally restricted to individual trips."""
    loads, routes, excluded = prepare(data)
    selected = _select(loads, routes, individual)
    return {**metrics(selected), "excluded_routes": excluded}


def compare(data):
    """Compare both modes on the same validated candidates and exclusion decisions."""
    loads, routes, excluded = prepare(data)
    baseline = _select(loads, routes, individual=True)
    coordinated = _select(loads, routes, individual=False)

    def saving(old, new):
        # Subtract before conversion to float, even for nearly equal totals.
        delta = old - new
        percent = (
            _as_float(round(Fraction(100 * delta, old), 4), "Savings percentage") if old else None
        )
        absolute = delta if isinstance(delta, int) else _as_float(delta, "Savings")
        return {"absolute": absolute, "percent": percent}

    return {
        "individual": {**metrics(baseline), "excluded_routes": excluded},
        "optimized": {**metrics(coordinated), "excluded_routes": [r.copy() for r in excluded]},
        "savings": {
            "km": saving(sum(r.km for r in baseline), sum(r.km for r in coordinated)),
            "cost": saving(sum(r.cost for r in baseline), sum(r.cost for r in coordinated)),
            "trips": saving(len(baseline), len(coordinated)),
        },
    }
