#!/usr/bin/env python3
"""Semantic checks for the central cross-project test catalogue."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / "test-vectors" / "central-test-catalogue.json"


def validate_catalogue(data: dict) -> list[str]:
    errors: list[str] = []
    tests = data.get("tests", [])
    ids = [item.get("id") for item in tests]
    if len(ids) != len(set(ids)):
        errors.append("test IDs must be unique")
    known_projects = set(data.get("projects", []))
    for item in tests:
        test_id = item.get("id", "<missing-id>")
        if not set(item.get("projects", [])) <= known_projects:
            errors.append(f"{test_id}: references a project absent from top-level projects")
        if item.get("equipment") == "NONE" and item.get("layer") in {"L3", "L4", "L5"}:
            errors.append(f"{test_id}: host/platform or hardware integration layer cannot declare equipment NONE")
        if item.get("status") == "NOT-RUN":
            errors.append(f"{test_id}: use catalogue status NOT-RUN only as an execution state, not evidence")
        if item.get("status") == "EXISTING-CI" and "execution" not in item:
            errors.append(f"{test_id}: EXISTING-CI requires a reproducible execution command")
        if item.get("scope") == "firmware-specific" and not any(
            token in (item.get("limitations", "") + item.get("expected", "")).lower()
            for token in ("firmware", "profile")
        ):
            errors.append(f"{test_id}: firmware-specific entry must state its profile boundary")
    return errors


def main() -> int:
    data = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    errors = validate_catalogue(data)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"PASS: {len(data['tests'])} central catalogue entries; IDs unique and references valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
