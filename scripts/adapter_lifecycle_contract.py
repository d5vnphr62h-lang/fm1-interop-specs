"""Synthetic-only reference model for MIDI adapter lifecycle contracts."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VECTORS = ROOT / "test-vectors" / "adapter-lifecycle-vectors.json"


def evaluate(case):
    op, data = case["operation"], case["input"]
    if op == "select":
        if "explicit_selection" in data and data["explicit_selection"] is None:
            return {"selected": None, "reason": "explicit_none"}
        candidates = data.get("candidates", [])
        if len(candidates) == 1:
            return {"selected": candidates[0], "reason": "sole_candidate"}
        return {"selected": None, "reason": "ambiguous" if candidates else "no_candidate"}
    if op == "note_pair":
        on = data["note_on"]
        return {"note_off": {k: on[k] for k in ("port", "channel", "note")}}
    if op == "disconnect_reconnect":
        return {"selected": data["reconnect"], "state": "rebound_same_id"} if data["disconnect"] == data["selected"] == data["reconnect"] else {"selected": None, "state": "not_rebound"}
    if op == "disconnect_no_failover":
        return {"selected": None, "state": "detached_no_failover"} if data["disconnect"] == data["selected"] else {"selected": data["selected"], "state": "unchanged"}
    raise ValueError(f"unsupported operation: {op}")


def validate(document):
    errors = []
    ids = set()
    for case in document.get("cases", []):
        cid = case.get("id")
        if cid in ids:
            errors.append(f"duplicate case ID: {cid}")
        ids.add(cid)
        try:
            actual = evaluate(case)
            if actual != case.get("expected"):
                errors.append(f"{cid}: expected {case.get('expected')!r}, got {actual!r}")
        except (KeyError, TypeError, ValueError) as exc:
            errors.append(f"{cid}: {exc}")
    return errors


def main():
    document = json.loads(VECTORS.read_text(encoding="utf-8"))
    errors = validate(document)
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"PASS: {len(document['cases'])} synthetic adapter lifecycle cases; no production adapter or hardware conformance implied.")


if __name__ == "__main__":
    main()
