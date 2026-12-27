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
        self.evidence = {"records": [{"record_id":"e.one","test_id":"PRO-001","evidence_class":"HOST-CI","result":"PASS","environment":{"kind":"CI"},"limitations":["scope limited"]}]}
        self.catalogue = {"tests":[{"id":"PRO-001"}]}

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

    def test_duplicate_profile_and_evidence_ids_rejected(self):
        self.mapping["profiles"].append(dict(self.mapping["profiles"][0]))
        self.evidence["records"].append(dict(self.evidence["records"][0]))
        errors = MODULE.validate(self.mapping, self.evidence, self.catalogue)
        self.assertIn("mapping profile IDs must be unique", errors)
        self.assertIn("evidence record IDs must be unique", errors)

if __name__ == "__main__":
    unittest.main()
