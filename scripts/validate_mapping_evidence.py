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
        if p.get("status") == "HARDWARE-VERIFIED":
            fw = p.get("firmware_scope", {})
            expected_identity = f"{fw.get('family', '')} {fw.get('version', '')}".strip()
            linked = [
                r for r in evidence_data.get("records", [])
                if r.get("profile_id") == pid
                and r.get("evidence_class") == "PHYSICAL-TESTED"
                and r.get("result") == "PASS"
                and r.get("firmware_identity") == expected_identity
            ]
            if not linked:
                errors.append(f"{pid}: HARDWARE-VERIFIED requires matching PASS PHYSICAL-TESTED evidence with exact firmware identity")
    tests_by_id = {t.get("id"): t for t in catalogue.get("tests", [])}
    profiles_by_id = {p.get("profile_id"): p for p in profiles}
    record_ids = [r.get("record_id") for r in evidence_data.get("records", [])]
    if len(record_ids) != len(set(record_ids)):
        errors.append("evidence record IDs must be unique")
    for r in evidence_data.get("records", []):
        rid = r.get("record_id", "<missing-record-id>")
        test = tests_by_id.get(r.get("test_id"))
        if test is None:
            errors.append(f"{rid}: references unknown central test ID {r.get('test_id')}")
        elif r.get("project") not in test.get("projects", []):
            errors.append(f"{rid}: project {r.get('project')} is not listed for test {r.get('test_id')}")
        profile_id = r.get("profile_id")
        if profile_id is not None and profile_id not in profiles_by_id:
            errors.append(f"{rid}: references unknown mapping profile {profile_id}")
        env = r.get("environment", {})
        if r.get("evidence_class") == "PHYSICAL-TESTED" and env.get("kind") != "PHYSICAL-HARDWARE":
            errors.append(f"{rid}: PHYSICAL-TESTED requires PHYSICAL-HARDWARE environment")
        if r.get("evidence_class") == "HOST-CI" and env.get("kind") != "CI":
            errors.append(f"{rid}: HOST-CI requires CI environment")
        extended_classes = {"HOST-INTEGRATION", "PHYSICAL-TESTED", "HARDWARE-BUILD"}
        if r.get("evidence_class") in extended_classes:
            campaign = r.get("campaign_details")
            required_campaign_fields = (
                "catalogue_revision", "procedure_revision", "operator", "requirements",
                "expected_result", "observed_result", "artifact_references", "reviewer_disposition"
            )
            if not isinstance(campaign, dict):
                errors.append(f"{rid}: extended evidence requires campaign_details")
            else:
                missing = [field for field in required_campaign_fields if not campaign.get(field)]
                if missing:
                    errors.append(f"{rid}: campaign_details missing required fields {', '.join(missing)}")
            if not r.get("observed_at"):
                errors.append(f"{rid}: extended evidence requires an exact observed_at timestamp")
        if r.get("evidence_class") == "HOST-INTEGRATION":
            if env.get("kind") != "HOST":
                errors.append(f"{rid}: HOST-INTEGRATION requires HOST environment")
            campaign = r.get("campaign_details", {})
            for field in ("host_model", "os_build", "app_version"):
                if not campaign.get(field):
                    errors.append(f"{rid}: HOST-INTEGRATION requires campaign_details.{field}")
        if r.get("evidence_class") == "PHYSICAL-TESTED":
            if not r.get("firmware_identity"):
                errors.append(f"{rid}: PHYSICAL-TESTED requires exact firmware_identity")
            campaign = r.get("campaign_details", {})
            for field in ("device_model", "hardware_revision", "host_model", "os_build", "cable_adapter", "port_ids", "midi_direction", "channel"):
                if not campaign.get(field):
                    errors.append(f"{rid}: PHYSICAL-TESTED requires campaign_details.{field}")
        if r.get("evidence_class") == "HARDWARE-BUILD" and env.get("kind") != "TARGET-TOOLCHAIN":
            errors.append(f"{rid}: HARDWARE-BUILD requires TARGET-TOOLCHAIN environment")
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
