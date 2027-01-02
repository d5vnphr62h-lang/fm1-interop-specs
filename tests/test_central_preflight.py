import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "central_preflight", ROOT / "scripts" / "central_preflight.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class CentralPreflightTests(unittest.TestCase):
    def test_partitions_every_test_once(self):
        data = {
            "catalogue_version": "0.1.0-draft",
            "tests": [
                {"id": "PRO-001", "equipment": "NONE", "status": "EXISTING-CI", "runner_project": "fm1-interop-specs", "projects": ["fm1-interop-specs"]},
                {"id": "HOST-001", "equipment": "HOST", "status": "PROPOSED"},
                {"id": "HW-USB-001", "equipment": "FM1+HOST", "status": "NOT-RUN"},
                {"id": "TARGET-001", "equipment": "TARGET_TOOLCHAIN", "status": "EXISTING-CI"},
                {"id": "MAP-001", "equipment": "NONE", "status": "PROPOSED"},
                {"id": "FM1UNE-DSP-001", "equipment": "NONE", "status": "EXISTING-CI", "runner_project": "fm1une", "projects": ["fm1une"]},
                {"id": "M55-ENG-001", "equipment": "NONE", "status": "EXISTING-CI", "runner_project": "moog55", "projects": ["moog55"]},
                {"id": "S760-PCM-001", "equipment": "NONE", "status": "EXISTING-CI", "runner_project": "rs760-for-fm1", "projects": ["rs760-for-fm1"]},
            ],
        }
        report = MODULE.build_preflight(data)
        groups = [
            report["central_no_device_ci_ready"],
            report["host_required"],
            report["fm1_hardware_required"],
            report["target_toolchain_required"],
            report["project_mapping_or_catalogue_follow_up"],
        ]
        flattened = [item for group in groups for item in group]
        self.assertCountEqual(flattened, ["PRO-001", "HOST-001", "HW-USB-001", "TARGET-001", "MAP-001", "FM1UNE-DSP-001", "M55-ENG-001", "S760-PCM-001"])
        self.assertEqual(len(flattened), len(set(flattened)))

    def test_existing_ci_without_device_is_ready(self):
        data = {"catalogue_version": "0.1.0-draft", "tests": [
            {"id": "MIDI-001", "equipment": "NONE", "status": "EXISTING-CI", "runner_project": "fm1-interop-specs", "projects": ["fm1-interop-specs", "fm1une", "moog55"]}
        ]}
        report = MODULE.build_preflight(data)
        self.assertEqual(report["central_no_device_ci_ready"], ["MIDI-001"])

    def test_shared_test_with_central_runner_and_downstream_scope_is_ready(self):
        data = {"catalogue_version": "0.1.0-draft", "tests": [
            {"id": "USB-001", "equipment": "NONE", "status": "EXISTING-CI", "runner_project": "fm1-interop-specs",
             "projects": ["fm1-interop-specs", "fm1une", "moog55", "rs760-for-fm1"]},
            {"id": "ADAPTER-001", "equipment": "NONE", "status": "EXISTING-CI", "runner_project": "fm1-interop-specs",
             "projects": ["fm1-interop-specs", "fm1une", "moog55", "rs760-for-fm1"]}
        ]}
        report = MODULE.build_preflight(data)
        self.assertCountEqual(report["central_no_device_ci_ready"], ["USB-001", "ADAPTER-001"])

    def test_project_local_existing_ci_is_not_central_ready(self):
        data = {"catalogue_version": "0.1.0-draft", "tests": [
            {"id": "FM1UNE-DSP-001", "equipment": "NONE", "status": "EXISTING-CI", "runner_project": "fm1une", "projects": ["fm1une"]},
            {"id": "M55-ENG-001", "equipment": "NONE", "status": "EXISTING-CI", "runner_project": "moog55", "projects": ["moog55"]},
            {"id": "S760-PCM-001", "equipment": "NONE", "status": "EXISTING-CI", "runner_project": "rs760-for-fm1", "projects": ["rs760-for-fm1"]}
        ]}
        report = MODULE.build_preflight(data)
        self.assertEqual(report["central_no_device_ci_ready"], [])
        self.assertCountEqual(report["project_mapping_or_catalogue_follow_up"],
                              ["FM1UNE-DSP-001", "M55-ENG-001", "S760-PCM-001"])


if __name__ == "__main__":
    unittest.main()
