# Mapping profiles and central evidence register

**Status: draft contract; examples are not hardware mappings.**

## Mapping profile separation

Each project/firmware combination has its own profile document. The shared schema describes the shape of a mapping; it does not define a universal FM-1 map.

Current placeholders in `test-vectors/mapping-profiles.json`:

- `fm1une.cc-map.proposed`: project proposal only; firmware identity unknown; no captured messages.
- `moog55.fm1link.adapter`: host-side source-reviewed adapter profile; it is not a physical FM-1 mapping.
- `rs760.fm1.project-proposal`: mapping contract pending; no source-to-action mapping asserted.

The `mappings` arrays are intentionally empty. Do not populate them with guessed CC numbers or control semantics. Each concrete mapping row must state source event, channel/number, destination, transform and implementation status. Firmware family/version and provenance must be recorded independently.

Profile status is not a confidence adjective. `HARDWARE-VERIFIED` requires a physical-capture provenance and a known firmware identity. Synthetic replay can validate the mapping logic against declared vectors, but cannot establish what physical firmware emits.

## Evidence register

`test-vectors/evidence-register.json` is a machine-readable record of observed test results. Every record binds:

- stable central test ID and project;
- PASS/FAIL/BLOCKED/etc. result and evidence class;
- exact 40-character commit SHA;
- workflow name and run URL;
- environment kind, host, firmware and transport;
- explicit limitations.

A PASS record is scoped to the listed test and environment. It must not be propagated to a downstream project, firmware or physical transport unless the evidence directly covers that exact target. Null firmware and transport fields in a CI record mean those dimensions were not tested.

The initial example records the Interspecs central CI run `52106865084` at commit `7fd24c33a01bc8e22028812f977a9964d407d3ab`. It validates central fixture/catalogue checks only; it is not evidence that FM1UNE, Moog or Roland project suites were freshly executed.

## Validation

Run:

```sh
check-jsonschema --schemafile schemas/mapping-profiles.schema.json test-vectors/mapping-profiles.json
check-jsonschema --schemafile schemas/evidence-register.schema.json test-vectors/evidence-register.json
python scripts/validate_mapping_evidence.py
python -m unittest discover -s tests -p "test_*.py" -v
```

The semantic validator rejects duplicate profile/evidence IDs, unknown central test references, mismatched CI/physical environment declarations, and hardware-verified profiles without physical-capture provenance and known firmware identity.
