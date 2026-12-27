import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "validate_central_test_catalogue", ROOT / "scripts" / "validate_central_test_catalogue.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class CentralCatalogueTests(unittest.TestCase):
    def setUp(self):
        self.valid = {
            "projects": ["fm1-interop-specs", "fm1une", "moog55", "rs760-for-fm1"],
            "tests": [{
                "id": "PRO-001", "projects": ["fm1-interop-specs"],
                "equipment": "NONE", "layer": "L1", "status": "EXISTING-CI", "runner_project": "fm1-interop-specs",
                "execution": "python scripts/check.py", "scope": "shared",
                "limitations": "Fixture only; no firmware conformance.",
                "expected": "Fixture validates."
            }]
        }

    def test_valid_catalogue(self):
        self.assertEqual(MODULE.validate_catalogue(self.valid), [])

    def test_duplicate_ids_rejected(self):
        self.valid["tests"].append(dict(self.valid["tests"][0]))
        self.assertIn("test IDs must be unique", MODULE.validate_catalogue(self.valid))

    def test_unknown_project_rejected(self):
        self.valid["tests"][0]["projects"] = ["unknown"]
        self.assertTrue(any("references a project absent" in e for e in MODULE.validate_catalogue(self.valid)))

    def test_executed_test_requires_runner_project(self):
        self.valid["tests"][0].pop("runner_project")
        self.assertTrue(any("requires a valid runner_project" in e for e in MODULE.validate_catalogue(self.valid)))

    def test_runner_project_must_be_in_project_scope(self):
        self.valid["tests"][0]["runner_project"] = "moog55"
        self.assertTrue(any("runner_project must be included" in e for e in MODULE.validate_catalogue(self.valid)))

    def test_hardware_layer_requires_equipment(self):
        self.valid["tests"][0]["layer"] = "L4"
        self.assertTrue(any("cannot declare equipment NONE" in e for e in MODULE.validate_catalogue(self.valid)))

    def test_firmware_specific_scope_requires_boundary(self):
        self.valid["tests"][0]["scope"] = "firmware-specific"
        self.valid["tests"][0]["limitations"] = "No generic claim."
        self.valid["tests"][0]["expected"] = "Expected mapping result."
        self.assertTrue(any("firmware-specific entry" in e for e in MODULE.validate_catalogue(self.valid)))


if __name__ == "__main__":
    unittest.main()
