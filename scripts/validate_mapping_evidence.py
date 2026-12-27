#!/usr/bin/env python3
"""Cross-check mapping profiles and evidence records against the central catalogue."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def validate(mapping_data: dict, evidence_data: dict, catalogue: dict) -> list[str]:
    errors: list[str] = []
    profiles = mapping_data.get("profiles", [])
    profile_ids = [p.get("profile_id") for p in profiles]
    if len(profile_ids) != len(set(profile_ids)):
        errors.append("mapping profile IDs must be unique")
    for p in profiles:
        pid = p.get("profile_id", "<missing-profile-id>")
        if p.get("status") == "HARDWARE-VERIFIED" and p.get("provenance", {}).get("kind") != "PHYSICAL-CAPTURE":
            errors.append(f"{pid}: HARDWARE-VERIFIED requires PHYSICAL-CAPTURE provenance")
        mids = [m.get("mapping_id") for m in p.get("mappings", [])]
        if len(mids) != len(set(mids)):
            errors.append(f"{pid}: mapping IDs must be unique within a profile")
        if p.get("firmware_scope", {}).get("identity_status") == "UNKNOWN" and p.get("status") == "HARDWARE-VERIFIED":
            errors.append(f"{pid}: unknown firmware identity cannot be hardware-verified")
    known_tests = {t.get("id") for t in catalogue.get("tests", [])}
    record_ids = [r.get("record_id") for r in evidence_data.get("records", [])]
    if len(record_ids) != len(set(record_ids)):
        errors.append("evidence record IDs must be unique")
    for r in evidence_data.get("records", []):
        rid = r.get("record_id", "<missing-record-id>")
        if r.get("test_id") not in known_tests:
            errors.append(f"{rid}: references unknown central test ID {r.get('test_id')}")
        env = r.get("environment", {})
        if r.get("evidence_class") == "PHYSICAL-TESTED" and env.get("kind") != "PHYSICAL-HARDWARE":
            errors.append(f"{rid}: PHYSICAL-TESTED requires PHYSICAL-HARDWARE environment")
        if r.get("evidence_class") == "HOST-CI" and env.get("kind") != "CI":
            errors.append(f"{rid}: HOST-CI requires CI environment")
        if r.get("result") == "PASS" and not r.get("limitations"):
            errors.append(f"{rid}: PASS evidence must state its scope/limitations")
    return errors

def main() -> int:
    mapping = json.loads((ROOT / "test-vectors/mapping-profiles.json").read_text())
    evidence = json.loads((ROOT / "test-vectors/evidence-register.json").read_text())
    catalogue = json.loads((ROOT / "test-vectors/central-test-catalogue.json").read_text())
    errors = validate(mapping, evidence, catalogue)
    if errors:
        for error in errors: print(f"ERROR: {error}")
        return 1
    print(f"PASS: {len(mapping['profiles'])} mapping profiles; {len(evidence['records'])} evidence records; references and evidence boundaries valid.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
