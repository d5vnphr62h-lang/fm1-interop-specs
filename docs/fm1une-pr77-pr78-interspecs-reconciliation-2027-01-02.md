# FM1UNE PR #77/#78 — InterSpecs reconciliation note

**Date:** 2027-01-02  
**Source repository:** `d5vnphr62h-lang/fm1une`  
**InterSpecs destination:** PR #19, `draft/central-validation-hub`  
**No FM1UNE or M55 product source was changed by this reconciliation.**

## PR #77 — router disconnect/resynchronization

Source reviewed at exact head `d6187db9481a4584629780b17a5e237f03459dbb`.

Reusable generic behaviours:
- disconnect resets the affected source's partial MIDI parser state;
- disconnect clears that source's held-note ownership and propagates a source-wide runtime release event;
- other source owners remain intact;
- queue overflow has an explicit panic/resynchronization path so router and runtime ownership converge;
- the C router explicitly declares serialized single-owner/single-thread semantics rather than claiming ISR-safe or lock-free operation.

InterSpecs now extends the existing synthetic adapter lifecycle contract with `ADAPTER-DISCONNECT-001` and `ADAPTER-OVERFLOW-001`, indexed as `ROUTE-004`. The source attribution is retained. The generic vectors do not copy FM1UNE queue capacity, enum values, C structs or runtime APIs.

Open product boundary: the FM1UNE C router uses USB/BLE/LOCAL source classes, not distinct physical endpoint IDs. If a project supports multiple endpoints of one transport, it needs endpoint-aware ownership or an explicit one-endpoint constraint. The producer/consumer topology must be stated and tested by each product.

### Exact-head evidence

- FM1U WebPlayer CI run [53229692669](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53229692669): PASS.
- FM1U WebPlayer checks/native C tests run [53229692690](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53229692690): PASS.
- CodeQL run [53229692678](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53229692678): PASS.
- Isolated PI32v2 probe run [53229692654](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53229692654): PASS; probe only, not full runtime.
- Native iOS Host run [53229692807](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53229692807): final **SUCCESS** after rerunning the cancelled Swift-core-test job. Swift core tests, JavaScript bridge bootstrap, shared MIDI validator and iOS Simulator build all completed successfully. This is native host/simulator evidence only; no physical iPhone/FM-1 test is claimed.

## iOS native bridge lifecycle

FM1UNE PR #77's `docs/IOS_COREMIDI_BRIDGE_CONTRACT.md` and Swift/JavaScript source provide a useful source-backed example for a generic native MIDI host lifecycle contract. InterSpecs now records HOST-005 as PROPOSED and separates permission, endpoint enumeration, selection, data flow, disconnect, send failure and teardown.

M55 relevance is limited to its iOS WebPlayer host-access boundary. The CoreMIDI implementation, FM1UNE message envelope, CC mapping and product runtime remain FM1UNE-owned. M55 requires its own adapter and exact-head native/physical acceptance.

## PR #78 — parameter registry method

FM1UNE PR #78 at exact head `ee0d1620071d2a386b037b17da2690dccecb0090` audits the actual app CC table against documentation and tests registry IDs/values against the source `CC` object. The source-derived registry and method are already documented in InterSpecs `docs/fm1une-parameter-registry-source-review.md`.

Both FM1UNE WebPlayer CI workflows and CodeQL/isolated probe passed on the recorded exact head. This is source-consistency evidence, not owner approval, firmware mapping or physical FM-1 evidence. No FM1UNE CC numbers or meanings are transferred into M55.

## M55 adoption boundary

No M55 implementation change is made or implied. If M55 later adopts these contracts, implementation belongs in `moog55`, with its own source identities, note ownership, queue topology, panel protocol and tests. InterSpecs remains a generic contract/evidence catalogue, not a shared product runtime.
