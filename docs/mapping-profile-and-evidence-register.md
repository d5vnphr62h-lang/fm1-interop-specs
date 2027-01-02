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

The register includes central Interspecs CI records with exact run URLs and commit SHAs. Eight central test results from run `52141046957` are recorded against its exact PR merge commit, with narrow HOST-CI limitations. Each record states the narrow validation scope; none should be read as evidence that FM1UNE, Moog or Roland project suites were freshly executed.

Extended `HOST-INTEGRATION`, `PHYSICAL-TESTED` and `HARDWARE-BUILD` records must include the structured `campaign_details` object and exact `observed_at` timestamp. The semantic validator enforces campaign metadata completeness, environment class, and physical device/firmware/host/transport identity. A hardware mapping profile also requires a matching PASS physical evidence record for its exact profile and firmware identity. The current register contains no such physical records.

## Validation

Run:

```sh
check-jsonschema --schemafile schemas/mapping-profiles.schema.json test-vectors/mapping-profiles.json
check-jsonschema --schemafile schemas/evidence-register.schema.json test-vectors/evidence-register.json
python scripts/validate_mapping_evidence.py
python -m unittest discover -s tests -p "test_*.py" -v
```

The semantic validator rejects duplicate profile/evidence IDs, unknown central test references, mismatched CI/physical environment declarations, and hardware-verified profiles without physical-capture provenance and known firmware identity.

## Synthetic replay contract

`test-vectors/mapping-replay-vectors.json` contains synthetic-only examples for exact source matching and identity, scale, offset and lookup transforms. The replay engine is deliberately independent of the three project profiles: no fixture claims that a given CC number or event is emitted by FM-1 firmware or consumed by a production project adapter.

Unmatched event type, channel or controller number produces no action. A lookup miss also produces no action. Scale uses deterministic integer arithmetic and rejects a non-positive denominator. Batch replay additionally suppresses repeated event IDs and events returning from the declared destination side, providing a narrow synthetic duplicate/echo guard. The test vectors are intended to validate the shape and deterministic behavior of mapping contracts before project-specific adapters are connected.

Run:

```sh
check-jsonschema --schemafile schemas/mapping-replay-vectors.schema.json test-vectors/mapping-replay-vectors.json
python scripts/replay_mapping_vectors.py
```
