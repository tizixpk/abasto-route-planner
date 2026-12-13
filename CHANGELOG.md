# Changelog

## 0.3.0 — 2026-12-13

- Read settings, producers and routes from a CSV directory in all three CLI modes and through `load_scenario`.
- Add Spanish and English browser controls, adjustable loads, route explanations and a JSON download. Include a worked Spanish guide.
- Preserve decimal values when loading JSON. Reject duplicate keys, nonfinite numbers and out-of-range results.
- Distinguish missing individual routes, uncovered producers and overlapping candidates. `InfeasiblePlan` is a subclass of `PlanError`. A zero capacity override now raises an input error instead of reporting an infeasible scenario.
- Keep cost and capacity comparisons exact across decimal scales. Re-evaluate equivalent routes after scenario overrides.
- Add independent optimality checks, browser export tests, coverage and installed-package verification. Include examples and the offline demo in source distributions.

## 0.2.0
- Added scenario sensitivity analysis to the Python API and command-line interface.
- Added four synthetic cost/capacity scenarios and five focused tests.
- Documented infeasibility behavior and override semantics.

## 0.1.0
- Initial exact candidate-route selection prototype and comparison CLI.
