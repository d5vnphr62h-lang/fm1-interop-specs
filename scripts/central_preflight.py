#!/usr/bin/env python3
"""Print a no-device preflight view of the central test catalogue."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / "test-vectors" / "central-test-catalogue.json"


def build_preflight(data: dict) -> dict:
    tests = data["tests"]
    ready = [
        item for item in tests
        if item["equipment"] == "NONE"
        and item["status"] == "EXISTING-CI"
        and item.get("runner_project") == "fm1-interop-specs"
    ]
    host = [item for item in tests if item["equipment"] == "HOST"]
    hardware = [item for item in tests if item["equipment"] in {"FM1", "FM1+HOST"}]
    target_toolchain = [item for item in tests if item["equipment"] == "TARGET_TOOLCHAIN"]
    follow_up = [
        item for item in tests
        if item not in ready and item not in host and item not in hardware and item not in target_toolchain
    ]
    return {
        "catalogue_version": data["catalogue_version"],
        "central_no_device_ci_ready": [item["id"] for item in ready],
        "host_required": [item["id"] for item in host],
        "fm1_hardware_required": [item["id"] for item in hardware],
        "target_toolchain_required": [item["id"] for item in target_toolchain],
        "project_mapping_or_catalogue_follow_up": [item["id"] for item in follow_up],
        "counts": {
            "total": len(tests),
            "central_no_device_ci_ready": len(ready),
            "host_required": len(host),
            "fm1_hardware_required": len(hardware),
            "target_toolchain_required": len(target_toolchain),
            "project_mapping_or_catalogue_follow_up": len(follow_up),
        },
        "warning": "Classification only. This report does not execute tests or prove that project-local CI is green."
    }


def main() -> int:
    data = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    report = build_preflight(data)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
