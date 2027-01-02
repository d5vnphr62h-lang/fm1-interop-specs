import importlib.util
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "validate_mapping_evidence.py"
SPEC = importlib.util.spec_from_file_location("validate_mapping_evidence", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

class MappingEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.mapping = {"profiles": [{"profile_id":"p.one","status":"PROPOSED","provenance":{"kind":"DOCUMENTED-PROPOSAL"},"firmware_scope":{"identity_status":"UNKNOWN"},"mappings":[]}]}
        self.evidence = {"records": [{"record_id":"e.one","test_id":"PRO-001","project":"fm1-interop-specs","evidence_class":"HOST-CI","result":"PASS","environment":{"kind":"CI"},"limitations":["scope limited"]}]}
        self.catalogue = {"tests":[{"id":"PRO-001","projects":["fm1-interop-specs"]}]}

    def test_valid_records_pass(self):
        self.assertEqual(MODULE.validate(self.mapping, self.evidence, self.catalogue), [])

    def test_hardware_claim_requires_capture_and_known_firmware(self):
        p = self.mapping["profiles"][0]
        p["status"] = "HARDWARE-VERIFIED"
        errors = MODULE.validate(self.mapping, self.evidence, self.catalogue)
        self.assertTrue(any("PHYSICAL-CAPTURE" in e for e in errors))
        self.assertTrue(any("unknown firmware" in e for e in errors))

    def test_unknown_test_and_wrong_environment_rejected(self):
        r = self.evidence["records"][0]
        r["test_id"] = "UNKNOWN-999"
        r["environment"]["kind"] = "HOST"
        errors = MODULE.validate(self.mapping, self.evidence, self.catalogue)
        self.assertTrue(any("unknown central test ID" in e for e in errors))
        self.assertTrue(any("requires CI environment" in e for e in errors))

    def test_project_must_be_listed_for_catalogue_test(self):
        self.evidence["records"][0]["project"] = "moog55"
        errors = MODULE.validate(self.mapping, self.evidence, self.catalogue)
        self.assertTrue(any("is not listed for test" in e for e in errors))

    def test_unknown_profile_reference_rejected(self):
        self.evidence["records"][0]["profile_id"] = "missing.profile"
        errors = MODULE.validate(self.mapping, self.evidence, self.catalogue)
        self.assertTrue(any("unknown mapping profile" in e for e in errors))

    def test_hardware_verified_profile_requires_linked_physical_evidence(self):
        p = self.mapping["profiles"][0]
        p["status"] = "HARDWARE-VERIFIED"
        p["provenance"]["kind"] = "PHYSICAL-CAPTURE"
        p["firmware_scope"] = {"family": "FM-1", "version": "V16", "identity_status": "KNOWN"}
        self.evidence["records"][0].update({
            "evidence_class": "PHYSICAL-TESTED",
            "environment": {"kind": "PHYSICAL-HARDWARE"},
            "profile_id": p["profile_id"],
            "firmware_identity": "FM-1 V16",
            "observed_at": "2026-12-27T16:00:00Z",
            "campaign_details": {
                "catalogue_revision": "0.1.0-draft",
                "procedure_revision": "hw-map-v1",
                "operator": "test operator",
                "requirements": ["MIDI mapping capture"],
                "expected_result": "Captured note mapping is stable.",
                "observed_result": "Captured note mapping matched expected result.",
                "artifact_references": ["https://example.org/capture.log"],
                "reviewer_disposition": "Accepted for this test fixture.",
                "device_model": "FM-1",
                "hardware_revision": "rev-test",
                "host_model": "host-test",
                "os_build": "os-test",
                "cable_adapter": "USB-C",
                "port_ids": ["input-1"],
                "midi_direction": "device-to-host",
                "channel": 1,
                "deviations": []
            }
        })
        errors = MODULE.validate(self.mapping, self.evidence, self.catalogue)
        self.assertEqual(errors, [])

    def test_extended_evidence_requires_campaign_details_and_timestamp(self):
        r = self.evidence["records"][0]
        r["evidence_class"] = "PHYSICAL-TESTED"
        r["environment"] = {"kind": "PHYSICAL-HARDWARE"}
        errors = MODULE.validate(self.mapping, self.evidence, self.catalogue)
        self.assertTrue(any("requires campaign_details" in e for e in errors))
        self.assertTrue(any("requires an exact observed_at timestamp" in e for e in errors))

    def test_hardware_verified_profile_rejects_missing_linked_evidence(self):
        p = self.mapping["profiles"][0]
        p["status"] = "HARDWARE-VERIFIED"
        p["provenance"]["kind"] = "PHYSICAL-CAPTURE"
        p["firmware_scope"] = {"family": "FM-1", "version": "V16", "identity_status": "KNOWN"}
        errors = MODULE.validate(self.mapping, self.evidence, self.catalogue)
        self.assertTrue(any("requires matching PASS PHYSICAL-TESTED evidence" in e for e in errors))

    def test_duplicate_profile_and_evidence_ids_rejected(self):
        self.mapping["profiles"].append(dict(self.mapping["profiles"][0]))
        self.evidence["records"].append(dict(self.evidence["records"][0]))
        errors = MODULE.validate(self.mapping, self.evidence, self.catalogue)
        self.assertIn("mapping profile IDs must be unique", errors)
        self.assertIn("evidence record IDs must be unique", errors)

if __name__ == "__main__":
    unittest.main()
