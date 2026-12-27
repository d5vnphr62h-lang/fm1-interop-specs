# Synthetic MIDI adapter lifecycle contract

**Status: synthetic reference model only — not production adapter conformance.**

This contract adds deterministic central fixtures for lifecycle behavior that recurs across MIDI adapters. It is intentionally separate from project-specific adapter tests and does not infer a universal FM-1 mapping.

## Covered behavior

| Case | Contract |
|---|---|
| ADAPTER-SELECT-001 | A single candidate may be selected automatically. |
| ADAPTER-SELECT-002 | Multiple candidates are ambiguous; the adapter must not guess. |
| ADAPTER-SELECT-003 | An explicit no-port selection is retained. |
| ADAPTER-NOTE-001 | Note Off uses the port, channel and note captured at Note On, regardless of later route selection. |
| ADAPTER-LIFECYCLE-001 | Reconnection under the same port ID may rebind the selected endpoint. |
| ADAPTER-LIFECYCLE-002 | Disconnect clears the selected endpoint; another connected port is not silently selected. |

## Execution

```sh
check-jsonschema --schemafile schemas/adapter-lifecycle-vectors.schema.json test-vectors/adapter-lifecycle-vectors.json
python scripts/adapter_lifecycle_contract.py
python -m unittest tests/test_adapter_lifecycle_contract.py
```

The Python model is a reference implementation of the fixture contract, not an adapter implementation used by FM1UNE, Moog Modeler 55 or Roland S-760 × FM-1. Passing central CI establishes only that the schema and synthetic reference cases agree.

## Evidence boundary

- Evidence class: HOST-CI, synthetic reference fixtures.
- Does not prove production port enumeration, OS MIDI behavior, physical USB/BLE connection lifecycle, hardware mapping, or Note On/Off behavior on a physical FM-1.
- Project-specific tests remain authoritative for their own implementations. In particular, FM1UNE's reviewed WebPlayer adapter has no dedicated MIDI adapter test suite in the inspected source tree.
