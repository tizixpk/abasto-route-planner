"""Read scenarios from JSON files or three related UTF-8 CSV tables."""

import csv
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .planner import PlanError, number


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise PlanError(f"Duplicate JSON key {key!r}")
        result[key] = value
    return result


def _invalid_constant(token):
    raise PlanError(f"Invalid JSON number {token}")


def read_json(path: Path):
    """Read the original decimal values and reject silent last-key-wins updates."""
    try:
        with path.open(encoding="utf-8-sig") as stream:
            return json.load(
                stream,
                object_pairs_hook=_unique_keys,
                parse_constant=_invalid_constant,
                parse_float=Decimal,
            )
    except (ValueError, InvalidOperation, RecursionError) as exc:
        raise PlanError(f"{path.name}: {exc}") from exc


def _rows(path: Path, required: tuple[str, ...], optional: tuple[str, ...] = ()):
    """Match fields by header, never silently drop an extra column or short row."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        try:
            header = [s.strip() for s in next(reader, [])]
            if (
                len(set(header)) != len(header)
                or set(required) - set(header)
                or set(header) - set(required + optional)
            ):
                expected = ", ".join(required)
                if optional:
                    expected += f" (optional: {', '.join(optional)})"
                raise PlanError(f"{path.name}:1: expected unique columns {expected}")
            found = False
            for cells in reader:
                if not cells:
                    continue
                found = True
                location = f"{path.name}:{reader.line_num}"
                if len(cells) != len(header):
                    raise PlanError(f"{location}: expected {len(header)} fields, got {len(cells)}")
                row = dict(zip(header, (s.strip() for s in cells), strict=True))
                for key in required:
                    if not row[key]:
                        raise PlanError(f"{location}: missing {key}")
                yield location, row
            if not found:
                raise PlanError(f"{path.name}: expected at least one data row")
        except (csv.Error, UnicodeError) as exc:
            raise PlanError(f"{path.name}:{reader.line_num}: {exc}") from exc


def _read_csv(folder: Path) -> dict:
    keys = ("capacity_kg", "cost_per_km", "cost_per_trip")
    settings = {}
    for where, row in _rows(folder / "settings.csv", keys):
        if settings:
            raise PlanError(f"{where}: expected only one settings row")
        settings = {key: number(row[key], f"{where}: {key}") for key in keys}
        if not settings["capacity_kg"]:
            raise PlanError(f"{where}: capacity_kg must be positive")

    producers = {}
    for where, row in _rows(folder / "producers.csv", ("id", "kg")):
        name = row["id"]
        if "|" in name or name in producers:
            raise PlanError(f"{where}: producer IDs must be unique without '|'")
        producers[name] = number(row["kg"], f"{where}: kg")
        if not producers[name]:
            raise PlanError(f"{where}: kg must be positive")
        if len(producers) > 20:
            raise PlanError(f"{where}: at most 20 producers are supported")

    routes = []
    seen = set()
    columns = ("id", "producers", "km", "eligible")
    for where, row in _rows(folder / "routes.csv", columns, ("extra_cost",)):
        if row["id"] in seen:
            raise PlanError(f"{where}: duplicate route ID {row['id']!r}")
        seen.add(row["id"])
        members = [p.strip() for p in row["producers"].split("|")]
        if len(set(members)) != len(members):
            raise PlanError(f"{where}: repeated producer on route {row['id']!r}")
        for member in members:
            if member not in producers:
                raise PlanError(f"{where}: unknown producer {member!r}")
        eligible = row["eligible"].lower()
        if eligible not in ("true", "false"):
            raise PlanError(f"{where}: eligible must be true or false")
        routes.append(
            {
                "id": row["id"],
                "producers": members,
                "km": number(row["km"], f"{where}: km"),
                "eligible": eligible == "true",
                "extra_cost": number(row.get("extra_cost") or 0, f"{where}: extra_cost"),
            }
        )
    return {**settings, "producers": producers, "routes": routes}


def load_scenario(path: str | Path) -> dict:
    """Decode a JSON file or CSV directory for solve, compare or sensitivity.

    Decimal fields retain their precision. The planner checks domain constraints
    and feasibility. File system errors propagate as OSError.
    """
    path = Path(path)
    if path.is_dir():
        return _read_csv(path)
    scenario = read_json(path)
    if not isinstance(scenario, dict):
        raise PlanError(f"{path.name}: input must be an object")
    return scenario
