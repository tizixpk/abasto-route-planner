# Abasto Route Planner

[![Python CI](https://github.com/tizixpk/abasto-route-planner/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/tizixpk/abasto-route-planner/actions/workflows/ci.yml)
[Guía en español](https://github.com/tizixpk/abasto-route-planner/blob/main/docs/guia-es.md) · [CSV templates](https://github.com/tizixpk/abasto-route-planner/tree/main/examples/csv) · [Contributing](https://github.com/tizixpk/abasto-route-planner/blob/main/CONTRIBUTING.md) · [MIT license](https://github.com/tizixpk/abasto-route-planner/blob/main/LICENSE)

When is it cheaper for small food producers to share a trip? Abasto compares individual trips with the lowest-cost combination of routes you supply. It keeps loads together, serves each producer once and checks capacity and eligibility. The Python planner supports **1–20 producers** with no runtime dependencies.

**Try it offline.** Download [the standalone HTML demo](https://github.com/tizixpk/abasto-route-planner/releases/latest/download/abasto.html) and open it in a browser. You can also open `docs/index.html` from a local checkout. Switch between English and Spanish. Change loads, capacity, fees or eligibility, then choose **Download JSON** to reproduce the scenario in Python. The demo uses four producers, fixed distances and two possible shared trips. Inputs stay on your device.

![The synthetic example selects AB and CD for 990 cost units, compared with 1,680 for four individual trips.](https://raw.githubusercontent.com/tizixpk/abasto-route-planner/main/docs/planner.png)

## Run a comparison

Extract [the project ZIP](https://github.com/tizixpk/abasto-route-planner/archive/refs/heads/main.zip). Use Python 3.10 or newer from the project root. These commands work without installation.

```sh
python -m abasto_routes examples/abasto.json
python -m abasto_routes examples/csv
python -m abasto_routes examples/csv --sensitivity examples/sensitivity.json
```

To use the installed command, run `python -m pip install .` and then `abasto-routes examples/csv`. For an exported browser scenario, pass the path to the downloaded JSON. Find the wheel, example data and SHA-256 checksums in [GitHub Releases](https://github.com/tizixpk/abasto-route-planner/releases).

### Check the result by hand

The classroom data are **synthetic**. Each load weighs 500 kg. The vehicle carries 1,200 kg. Each trip costs 100 units plus 10 per km, before any extra fee.

| Trips | Individual cost | Shared cost | Break-even extra fee |
|---|---:|---:|---:|
| A and B | 420 + 380 = 800 | 100 + 37 × 10 = 470 | 330 |
| C and D | 480 + 400 = 880 | 100 + 42 × 10 = 520 | 360 |

Both shared trips fit. They move the same 2,000 kg in **2 trips instead of 4**, covering 79 km instead of 128 km. Total cost falls from 1,680 to 990 units, a 41.07% reduction under these assumptions. Cost per kg falls from 0.84 to 0.495.

Try a shared-trip fee of **330**. AB still wins because it ties on cost and travels fewer km. At **330.01**, the selection changes to A, B and CD. At 900 kg capacity with the original fees, only individual trips fit. At 499 kg, no producer can be served.

## Prepare your own inputs

Start with a copy of [the CSV folder](https://github.com/tizixpk/abasto-route-planner/tree/main/examples/csv). Keep all three files together. Use comma-separated UTF-8 text, a decimal point and no thousands separators. A UTF-8 byte order mark is accepted. Keep the header names, in any order. Blank lines are ignored and spaces around cells are trimmed.

| File | Columns | Rules |
|---|---|---|
| [settings.csv](https://github.com/tizixpk/abasto-route-planner/blob/main/examples/csv/settings.csv) | `capacity_kg`, `cost_per_km`, `cost_per_trip` | One row. Positive capacity and nonnegative costs in a common currency. |
| [producers.csv](https://github.com/tizixpk/abasto-route-planner/blob/main/examples/csv/producers.csv) | `id`, `kg` | One row per producer. Unique IDs without a vertical bar and positive loads. |
| [routes.csv](https://github.com/tizixpk/abasto-route-planner/blob/main/examples/csv/routes.csv) | `id`, `producers`, `km`, `eligible`, optional `extra_cost` | Unique route IDs. Join producer IDs with `A\|B`. Use total round-trip km and explicit `true` or `false`. A blank or omitted fee means zero. |

Alternatively, follow [the JSON example](https://github.com/tizixpk/abasto-route-planner/blob/main/examples/abasto.json). Map producer IDs to loads, use an array of IDs on each route and JSON booleans for eligibility. Duplicate object keys are rejected, including in sensitivity overrides.

```python
from abasto_routes import compare, load_scenario, solve

data = load_scenario("examples/csv")
plan = solve(data)
print([route["id"] for route in plan["routes"]])  # ['AB', 'CD']
print(compare(data)["savings"]["cost"])  # {'absolute': 690.0, 'percent': 41.0714}
```

### Interpret the output

- `compare` reports individual and optimized plans, excluded routes, and absolute and percentage savings. A zero baseline has no percentage, represented by JSON `null`. Negative distance savings mean the cheaper plan travels farther.
- `solve` or `--optimize-only` works without a single-producer route for every producer. A missing individual baseline can prevent comparison even when a shared plan exists.
- [Sensitivity scenarios](https://github.com/tizixpk/abasto-route-planner/blob/main/examples/sensitivity.json) independently replace capacity, either cost rate or specific route fees. The baseline must be feasible. A valid but infeasible alternative returns a reason and the next scenario still runs. Invalid overrides stop the analysis.
- The CLI writes JSON to standard output. On invalid input or an infeasible required plan, it writes an error to standard error and exits with code 2. In Python, catch `InfeasiblePlan` before its parent `PlanError` to distinguish infeasibility from a data error.

## Model and limitations

A trip costs `cost_per_trip + km × cost_per_km + extra_cost`. The solver drops ineligible and overweight candidates, retains the best route for each identical set of producers, then uses memoized bitmask search. It minimizes total cost, then distance, then the sorted route IDs. Decimal inputs are compared using exact fractions and scaled integers. Output metrics use floating-point numbers and percentages are rounded to four decimal places.

The solution is optimal over the supplied candidates. Search can take exponential time. The planner assumes unsplit loads, one common capacity and independently feasible trips. It does not generate routes, calculate road distances, enforce timetables or allocate drivers. Check actual roads, handling requirements, destinations and schedules before marking a route eligible. No field savings or adoption have been established.

## Verification and maintenance

Run `python -m unittest discover -s tests -v`. The suite includes an independent exhaustive search over 60 seeded scenarios and all 255 nonempty candidate subsets of an eight-route fixture. Browser tests check parity with Python, both languages, small screens and downloaded scenarios. See [the CI runs](https://github.com/tizixpk/abasto-route-planner/actions) and [full verification steps](https://github.com/tizixpk/abasto-route-planner/blob/main/CONTRIBUTING.md).

[@tizixpk](https://github.com/tizixpk) is the primary maintainer.

[Changes](https://github.com/tizixpk/abasto-route-planner/blob/main/CHANGELOG.md) · [Report a reproducible case](https://github.com/tizixpk/abasto-route-planner/issues/new/choose) · [Security and privacy](https://github.com/tizixpk/abasto-route-planner/blob/main/SECURITY.md)

Independent classroom checks and anonymized comparisons are welcome. The next modeling questions are time windows, driver schedules and vehicles of different capacities.
