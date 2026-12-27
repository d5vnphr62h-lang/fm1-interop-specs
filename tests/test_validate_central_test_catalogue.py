import unittest

from validate_central_test_catalogue import validate_catalogue


class CentralCatalogueTests(unittest.TestCase):
    def setUp(self):
        self.valid = {
            "projects": ["fm1-interop-specs"],
            "tests": [{
                "id": "PRO-001", "projects": ["fm1-interop-specs"],
                "equipment": "NONE", "layer": "L1", "status": "EXISTING-CI",
                "execution": "python scripts/check.py", "scope": "shared",
                "limitations": "Fixture only; no firmware conformance.",
                "expected": "Fixture validates."
            }]
        }

    def test_valid_catalogue(self):
        self.assertEqual(validate_catalogue(self.valid), [])

    def test_duplicate_ids_rejected(self):
        self.valid["tests"].append(dict(self.valid["tests"][0]))
        self.assertIn("test IDs must be unique", validate_catalogue(self.valid))

    def test_unknown_project_rejected(self):
        self.valid["tests"][0]["projects"] = ["unknown"]
        self.assertTrue(any("references a project absent" in e for e in validate_catalogue(self.valid)))

    def test_hardware_layer_requires_equipment(self):
        self.valid["tests"][0]["layer"] = "L4"
        self.assertTrue(any("cannot declare equipment NONE" in e for e in validate_catalogue(self.valid)))

    def test_firmware_specific_scope_requires_boundary(self):
        self.valid["tests"][0]["scope"] = "firmware-specific"
        self.valid["tests"][0]["limitations"] = "No generic claim."
        self.valid["tests"][0]["expected"] = "Expected mapping result."
        self.assertTrue(any("firmware-specific entry" in e for e in validate_catalogue(self.valid)))


if __name__ == "__main__":
    unittest.main()
