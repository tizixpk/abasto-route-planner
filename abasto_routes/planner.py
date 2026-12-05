"""Exact set-partitioning over prevalidated candidate routes (small instances)."""
from dataclasses import dataclass
from functools import lru_cache
from decimal import Decimal, InvalidOperation

class PlanError(ValueError):
    """Invalid input or infeasible scenario."""

@dataclass(frozen=True)
class Route:
    name: str
    mask: int
    producers: tuple[str, ...]
    kg: Decimal
    km: Decimal
    cost: Decimal


def number(value, label):
    try:
        if isinstance(value, bool):
            raise ValueError
        n = Decimal(str(value))
        if not n.is_finite() or n < 0:
            raise ValueError
        return n
    except (ValueError, InvalidOperation):
        raise PlanError(f'{label} must be a finite nonnegative number') from None


def prepare(data):
    if not isinstance(data, dict):
        raise PlanError('Input must be an object')
    producers = data.get('producers')
    if not isinstance(producers, dict) or not 1 <= len(producers) <= 20:
        raise PlanError('Provide 1–20 producers as an object of ID: kg')
    if any(not isinstance(p, str) or not p.strip() for p in producers):
        raise PlanError('Producer IDs must be nonempty strings')
    loads = {p: number(v, f'load {p}') for p, v in producers.items()}
    if any(v == 0 for v in loads.values()):
        raise PlanError('Each producer must have a positive load')
    bits = {p: 1 << i for i, p in enumerate(loads)}
    cap = number(data.get('capacity_kg'), 'capacity_kg')
    variable = number(data.get('cost_per_km'), 'cost_per_km')
    fixed = number(data.get('cost_per_trip'), 'cost_per_trip')
    if cap == 0:
        raise PlanError('Capacity must be positive')
    items = data.get('routes')
    if not isinstance(items, list) or not items:
        raise PlanError('Provide a nonempty list of candidate routes')
    seen, routes, excluded = set(), [], []
    for item in items:
        if not isinstance(item, dict):
            raise PlanError('Each route must be an object')
        name, ps = item.get('id'), item.get('producers')
        if not isinstance(name, str) or not name.strip() or name in seen:
            raise PlanError('Route IDs must be unique nonempty strings')
        seen.add(name)
        if (not isinstance(ps, list) or not ps or any(not isinstance(p, str) or p not in loads for p in ps) or len(set(ps)) != len(ps)):
            raise PlanError(f'Invalid producer list on {name}')
        km = number(item.get('km'), f'km on {name}')
        extra = number(item.get('extra_cost', 0), f'extra cost on {name}')
        if not isinstance(item.get('eligible'), bool):
            raise PlanError(f'Route {name} needs explicit boolean eligible')
        kg = sum((loads[p] for p in ps), Decimal(0))
        if not item['eligible'] or kg > cap:
            excluded.append({'id': name, 'reason': 'not eligible' if not item['eligible'] else 'capacity exceeded'})
            continue
        routes.append(Route(name, sum(bits[p] for p in ps), tuple(ps), kg, km, fixed + km * variable + extra))
    return loads, routes, excluded


def choose(routes, count):
    by_bit = [[] for _ in range(count)]
    for route in routes:
        for i in range(count):
            if route.mask & (1 << i):
                by_bit[i].append(route)
    @lru_cache(None)
    def best(remaining):
        if not remaining:
            return Decimal(0), Decimal(0), ()
        i = (remaining & -remaining).bit_length() - 1
        answer = None
        for r in by_bit[i]:
            if r.mask & remaining != r.mask:
                continue
            tail = best(remaining ^ r.mask)
            if tail is None:
                continue
            candidate = (r.cost + tail[0], r.km + tail[1], tuple(sorted((r.name,) + tail[2])))
            if answer is None or candidate < answer:
                answer = candidate
        return answer
    result = best((1 << count) - 1)
    if result is None:
        raise PlanError('No feasible exact cover: some loads cannot be served together or individually')
    ids = set(result[2])
    return sorted((r for r in routes if r.name in ids), key=lambda r: r.name)


def metrics(routes):
    km = sum((r.km for r in routes), Decimal(0))
    kg = sum((r.kg for r in routes), Decimal(0))
    cost = sum((r.cost for r in routes), Decimal(0))
    return {'trips': len(routes), 'kg': float(kg), 'km': float(km), 'cost': float(cost),
            'cost_per_kg': float(cost/kg), 'km_per_tonne': float(km*1000/kg),
            'routes': [{'id': r.name, 'producers': list(r.producers), 'kg': float(r.kg), 'km': float(r.km), 'cost': float(r.cost)} for r in routes]}


def solve(data, individual=False):
    loads, routes, excluded = prepare(data)
    if individual:
        routes = [r for r in routes if len(r.producers) == 1]
    return {**metrics(choose(routes, len(loads))), 'excluded_routes': excluded}


def compare(data):
    baseline, coordinated = solve(data, individual=True), solve(data)
    def saving(key):
        old, new = baseline[key], coordinated[key]
        return {'absolute': old-new, 'percent': round(100*(old-new)/old, 4) if old else None}
    return {'individual': baseline, 'optimized': coordinated, 'savings': {k: saving(k) for k in ('km', 'cost', 'trips')}}
