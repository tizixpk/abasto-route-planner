"""Console entry point for abasto-routes."""

import argparse
import json
import sys
from pathlib import Path

from . import __version__, compare, load_scenario, sensitivity, solve
from .inputs import read_json


def main():
    parser = argparse.ArgumentParser(
        prog="abasto-routes", description="Compare individual and cooperative transport routes."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "scenario", type=Path, help="JSON file or folder with settings, producers and routes CSVs"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--optimize-only", action="store_true", help="Skip individual baseline")
    mode.add_argument("--sensitivity", type=Path, help="JSON list of alternative assumptions")
    args = parser.parse_args()
    try:
        data = load_scenario(args.scenario)
        if args.sensitivity:
            result = sensitivity(data, read_json(args.sensitivity))
        else:
            result = solve(data) if args.optimize_only else compare(data)
        output = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
