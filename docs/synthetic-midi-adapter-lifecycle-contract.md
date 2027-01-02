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
| ADAPTER-DISCONNECT-001 | A source disconnect resets that source's partial parser state, releases all its channels/notes, and leaves other sources' held notes intact; a source-scoped runtime release event is propagated. |
| ADAPTER-OVERFLOW-001 | If a critical event is lost because a bounded queue overflows, router ownership and runtime-held notes converge through an explicit panic/resynchronization policy. The current reference vector uses global All Notes Off as the conservative recovery.

## Execution

```sh
check-jsonschema --schemafile schemas/adapter-lifecycle-vectors.schema.json test-vectors/adapter-lifecycle-vectors.json
python scripts/adapter_lifecycle_contract.py
python -m unittest tests/test_adapter_lifecycle_contract.py
```

The Python model is a reference implementation of the fixture contract, not an adapter implementation used by FM1UNE, Moog Modeler 55 or Roland S-760 × FM-1.

The new disconnect and overflow vectors are generalized from the source-level follow-up in FM1UNE Draft PR #77 (head `d6187db9481a4584629780b17a5e237f03459dbb`). They preserve the distinction between source-scoped disconnect cleanup and global overflow panic. They do not require products to copy FM1UNE's C data structures, queue capacity, source enum or threading model. A product must document its actual producer/consumer topology and use either a serialized single owner or a separately proven concurrency contract. Passing central CI establishes only that the schema and synthetic reference cases agree.

## Evidence boundary

- Evidence class: HOST-CI, synthetic reference fixtures.
- Does not prove production port enumeration, OS MIDI behavior, physical USB/BLE connection lifecycle, hardware mapping, or Note On/Off behavior on a physical FM-1.
- Project-specific tests remain authoritative for their own implementations. FM1UNE PR #77's C tests are product-local evidence; central vectors do not certify its production adapter or any M55/Roland implementation.

The FM1UNE C router currently uses USB/BLE/LOCAL source classes, not distinct physical endpoint IDs. That is a documented candidate limitation, not a shared identity requirement. Projects supporting multiple endpoints within one transport must either preserve endpoint identity in ownership or explicitly constrain and reject ambiguous multi-endpoint use.
