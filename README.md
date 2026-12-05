# Abasto Route Planner

[![Python CI](https://github.com/tizixpk/abasto-route-planner/actions/workflows/ci.yml/badge.svg)](https://github.com/tizixpk/abasto-route-planner/actions/workflows/ci.yml)

A small open-source Python toolkit for comparing individual and cooperative food transport. It selects the lowest-cost combination of **predefined, eligible routes**, serves every producer exactly once, and checks vehicle capacity. Designed as an educational and early planning tool for small producer networks.

**Status:** initial prototype, v0.2.0. The included example is synthetic; no real-world savings or adoption are claimed.

## Interactive browser demo

Open `docs/index.html` locally in a browser to explore the four-producer classroom scenario without installing Python. Change capacity, costs, and route eligibility to compare outcomes. The demo is a standalone JavaScript implementation of the fixed example, not a general-purpose routing engine. Inputs remain local.

## Quick start

Requires Python 3.10+; no runtime dependencies. From the repository root:

```sh
python -m abasto_routes examples/abasto.json
python -m unittest discover -s tests -v
```

Optional local install: `python -m pip install .` then `abasto-routes examples/abasto.json`.

## Reproducibility and quality checks

The CI workflow tests Python 3.10–3.13, checks the command-line examples, compares the exact optimizer with an independent exhaustive search over 60 seeded synthetic scenarios, verifies the browser demo against the Python model in Chromium, and builds and installs a wheel. See [CI runs](https://github.com/tizixpk/abasto-route-planner/actions/workflows/ci.yml) for actual results; the test suite is on the main branch and may be newer than the release tag.

To run the browser checks locally after installing the package:

```sh
python -m pip install playwright
python -m playwright install chromium
python -m unittest discover -s browser_tests -v
```

## Example result

| Metric | Individual | Optimized |
|---|---:|---:|
| Trips | 4 | 2 |
| Total load (kg) | 2,000 | 2,000 |
| Distance (km) | 128 | 79 |
| Cost (hypothetical units) | 1,680 | 990 |
| Cost/kg | 0.84 | 0.495 |

Distance savings: 38.28%; cost savings: 41.07%, **under these assumptions only**.

## Input format

See `examples/abasto.json`. `producers` maps unique IDs to positive loads in kg. `capacity_kg` is the common vehicle capacity; `cost_per_km` and `cost_per_trip` are nonnegative costs in a common currency. Each candidate route supplies a unique `id`, its `producers`, total round-trip `km`, and an explicit boolean `eligible`. Optional `extra_cost` accounts for route-specific handling or coordination. Set `eligible` to true only after checking timing, destinations, food handling, road restrictions and other applicable constraints externally. The example assumes these checks purely for demonstration.

## Model

Minimize the sum of fixed, distance-based and extra costs of selected routes. Every producer must be assigned to exactly one selected route. Ineligible or over-capacity routes are excluded. A memoized bitmask dynamic program finds the exact optimum over the given candidates; ties are broken by lower distance and then route IDs. The individual baseline permits only single-producer routes. The result is conditional on the candidate set, not a global optimum over the road network.

## Scope and limitations

- Up to 20 producers; exact optimization is exponential in the worst case. Not intended for large fleets.
- Does not generate routes, calculate road distances, or enforce time windows internally. Operators must validate candidate itineraries.
- Assumes a common capacity, unsplit loads, and independently feasible trips. Fleet schedules, pay, labor effects, emissions and food safety are not inferred. Include relevant costs and validate feasibility before operational decisions.
- Do not use identifiable household or worker data in public examples.

## Sensitivity analysis

```sh
python -m abasto_routes examples/abasto.json --sensitivity examples/sensitivity.json
```

Compare fuel-cost increases, coordination fees and smaller vehicle capacities. Each scenario independently overrides baseline inputs and returns a new optimized solution or an infeasibility explanation. Route-specific extra costs are replacements, not additions to any existing extra cost. Results remain hypothetical.

## Roadmap

CSV import, explicit time-window and driver schedule checks, heterogeneous vehicle capacity, and external validation with consenting users. These are planned, not implemented. See CONTRIBUTING.md for ways to help.

## Feedback and validation

We welcome reproducible, anonymized scenarios and feedback from educators, small producers, and developers. Please describe the candidate routes, capacity, expected behavior, and limitations in an issue. Do not include private addresses, credentials, or identifiable operational records. No deployment or adoption is claimed until independent evidence is available.

## Español

Herramienta educativa para comparar viajes individuales y coordinados de pequeños productores. El ejemplo de Abasto usa datos ficticios: no representa un relevamiento real. Los recorridos posibles deben ser definidos y validados antes de ejecutar el modelo. Para probarlo, ejecutá `python -m abasto_routes examples/abasto.json`.

MIT license.
