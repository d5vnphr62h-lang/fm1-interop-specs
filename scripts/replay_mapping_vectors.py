#!/usr/bin/env python3
"""Replay synthetic mapping vectors; this is not a hardware mapping detector."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def replay(case: dict) -> dict | None:
    event = case["input"]
    mapping = case["mapping"]
    source = mapping["source"]
    if any(event[k] != source[k] for k in ("event", "channel", "number")):
        return None
    value = event["value"]
    transform = mapping["transform"]
    kind, params = transform["kind"], transform["parameters"]
    if kind == "IDENTITY":
        out = value
    elif kind == "SCALE":
        numerator, denominator = params["numerator"], params["denominator"]
        if denominator <= 0:
            raise ValueError("SCALE denominator must be positive")
        product = value * numerator
        # Round half away from zero using integer arithmetic.
        sign = -1 if product < 0 else 1
        out = sign * ((abs(product) * 2 + denominator) // (2 * denominator))
    elif kind == "OFFSET":
        out = value + params["offset"]
    elif kind == "LOOKUP":
        table = params["table"]
        key = str(value)
        if key not in table:
            return None
        out = table[key]
    else:
        raise ValueError(f"unsupported transform: {kind}")
    return {"action": mapping["action"], "target": mapping["target"], "value": out}


def replay_batch(events: list[dict], mapping: dict) -> list[dict]:
    """Replay a stream with deterministic duplicate-ID and return-echo suppression.

    destination_origin identifies the side that would receive the mapped action.
    Events already originating from that side are suppressed to prevent a
    returned event from being mapped back into its source.
    """
    seen: set[str] = set()
    outputs: list[dict] = []
    for event in events:
        event_id = event["event_id"]
        if event_id in seen:
            continue
        seen.add(event_id)
        if event["origin"] == mapping["destination_origin"]:
            continue
        case = {"input": event, "mapping": mapping}
        result = replay(case)
        if result is not None:
            outputs.append(result)
    return outputs

def validate(data: dict) -> list[str]:
    errors: list[str] = []
    ids = [case["case_id"] for case in data["cases"]]
    if len(ids) != len(set(ids)):
        errors.append("mapping replay case IDs must be unique")
    for case in data["cases"]:
        try:
            actual = replay(case)
        except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
            errors.append(f"{case['case_id']}: replay error: {exc}")
            continue
        if actual != case["expected"]:
            errors.append(f"{case['case_id']}: expected {case['expected']!r}, got {actual!r}")
    return errors

def main() -> int:
    data = json.loads((ROOT / "test-vectors/mapping-replay-vectors.json").read_text())
    errors = validate(data)
    if errors:
        for error in errors: print(f"ERROR: {error}")
        return 1
    print(f"PASS: {len(data['cases'])} synthetic mapping replay cases; no hardware mapping implied.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
