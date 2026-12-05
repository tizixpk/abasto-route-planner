import argparse
import json
import sys
from pathlib import Path
from .planner import compare, solve, PlanError
from .sensitivity import sensitivity


def main():
    parser = argparse.ArgumentParser(description='Compare individual and cooperative transport routes.')
    parser.add_argument('scenario', type=Path, help='JSON scenario file')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--optimize-only', action='store_true', help='Skip individual baseline')
    mode.add_argument('--sensitivity', type=Path, help='JSON list of alternative assumptions')
    args = parser.parse_args()
    try:
        data = json.loads(args.scenario.read_text(encoding='utf-8'))
        if args.sensitivity:
            result = sensitivity(data, json.loads(args.sensitivity.read_text(encoding='utf-8')))
        else:
            result = solve(data) if args.optimize_only else compare(data)
    except (OSError, ValueError, PlanError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
