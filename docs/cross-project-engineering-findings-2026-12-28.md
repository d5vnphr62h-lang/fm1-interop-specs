# Reusable FM-1 engineering findings across projects — 2026-12-28

**Status:** Research synthesis / design guidance only. Not a firmware specification, not implementation approval, not target certification.

**Scope:** Only principles that can reasonably be reused across FM-1-related projects. Device-, platform-, DSP-, firmware- and product-specific facts remain in their owning repositories.

## 1. Executive summary

The following principles are reusable across FM-1 projects:

1. Treat the exact pinned platform, BSP, toolchain and build configuration as authoritative. "FM-1" is not one invariant runtime contract.
2. Define audio work against the actual DMA half-buffer deadline and worst-case callback duration, not average CPU load or host benchmark speed.
3. Keep transport decoding, protocol parsing, file/storage work, validation and application commit outside audio/DSP interrupt callbacks.
4. Give each mutable runtime object one explicit owner. Other contexts publish bounded commands or immutable snapshots; they do not mutate live DSP state concurrently.
5. Use SPSC queues only after proving one producer and one consumer. Multiple callbacks or ISR sources require serialization or a deliberately designed multi-producer primitive.
6. Make overflow, disconnect, stale events, retry, timeout and recovery behavior explicit. Silent loss is not a valid general-purpose policy for stateful events.
7. Keep host tests, target compile/link evidence, target timing measurements and physical hardware acceptance as separate evidence classes.
8. Treat memory placement and RAM-resident hot paths as measured engineering choices. Verify exact linker sections, call graphs, helper functions, stack use and runtime headroom.

## 2. Platform identity is part of every claim

The same physical FM-1 product family can be built against different platform families, BSP revisions, compiler settings and audio block configurations. Therefore every technical claim should record:

- repository and exact source commit;
- platform/base and BSP commits;
- compiler/toolchain version and relevant flags;
- target hardware identity and known chip/board revision;
- enabled feature flags;
- sample rate and actual callback/DMA frame count;
- linker layout and memory section sizes where relevant.

Do not transfer a timing, memory, input, MIDI, USB-audio or CPU2 claim from one firmware family to another without checking the exact source and build configuration.

## 3. Real-time execution boundary

The reusable rule is to keep the audio callback bounded and deterministic.

- Transport-specific packet decoding belongs in its transport adapter.
- SysEx stream decoding and message reassembly belong in a non-audio context.
- Application-level validation and commit are separate from transport/frame acceptance.
- Audio processing consumes already validated and committed state.
- File access, storage I/O, allocation, unbounded parsing, logging and blocking waits do not belong in the audio callback.
- A callback must process a fixed, measured amount of control work; "drain until empty" is not a bounded contract if producers can continue publishing.

For a real-time claim, measure maximum block time, late DMA halves, deadline misses and underruns separately. Average load is useful for trend analysis but cannot replace peak timing.

## 4. Mutable ownership and handoff

For each mutable object, document:
- sole writer/owner;
- readers and their execution contexts;
- lifetime and reset conditions;
- publication and synchronization mechanism;
- behavior during disconnect, reset and shutdown.

A parameter snapshot and an ordered event queue solve different problems:
- latest-value snapshots are suitable for absolute parameters where intermediate values may be coalesced;
- ordered commands are required for events whose edges/order matter, such as Note On/Off, transport commands and commit operations.

Do not infer concurrency safety from `volatile`, a CPU2 mailbox barrier, or a critical section documented for a different purpose. A synchronization primitive is valid only within its documented execution-context and memory-order contract.

## 5. Bounded buffering and failure semantics

A reusable buffer contract should state:
- physical and usable capacity;
- record size and alignment;
- producer and consumer counts;
- index/wrap semantics;
- whether producers can run in interrupt context;
- overflow detection and counter ownership;
- stale-event and disconnect behavior;
- recovery/resynchronization procedure.

A queue that drops a release event, transaction frame or stop command can leave application state inconsistent. Every full condition needs an explicit policy and observable diagnostic. If the underlying platform queue silently drops events, the consuming project must not claim lossless operation until a tested recovery path exists.

## 6. Memory and hot-path evidence

Memory estimates are not linker proof. For each target candidate, inspect:
- exact ELF and linker map;
- `.data`, `.bss`, pool, RAM code, cache-RAM and stack regions;
- alignment and complete DMA buffer spans;
- persistent workspace sizes and ownership;
- stack high-water where measurable;
- hot function placement and recursive call graph;
- compiler-generated helper calls and data/constant references.

Moving code into SRAM can improve a measured hot path, but it can also consume scarce RAM or introduce unsafe calls into XIP code. Profile first, inspect the complete call graph, and compare before/after on the same target workload.

## 7. Single-core baseline and optional second core

A single-core implementation is the preferred initial correctness baseline unless target evidence justifies otherwise. A second core adds:
- explicit disjoint ownership;
- shared-memory publication and lifetime rules;
- bounded job completion;
- worker-failure detection;
- fallback behavior;
- stack and memory accounting;
- deadline analysis including join/wait overhead.

Do not split one mutable DSP aggregate across cores merely to parallelize it. Prove a single-core path first and retain a tested fallback if a worker is later introduced.

## 8. Evidence vocabulary

Use precise, non-interchangeable labels:

| Label | What it establishes | What it does not establish |
|---|---|---|
| SOURCE-REVIEWED | Behavior visible in named source at an exact revision | That the source is built or active in a target candidate |
| SCHEMA/CATALOGUE-CI | Fixture structure and implemented catalogue checks pass | Production parser or transport conformance |
| HOST-CI | A specific host test passes on an exact commit | MCU timing, physical transport or device behavior |
| TARGET-COMPILE/LINK | Candidate compiles/links for the target | Installation, runtime behavior or deadline compliance |
| TARGET-MEASURED | Instrumented workload measured on named physical target | Untested configurations or broader hardware validation |
| HARDWARE-VALIDATED | Named acceptance procedure completed on named hardware/firmware | Other firmware versions, hosts or transport profiles |
| DESIGN PROPOSAL | A documented proposed contract or approach | Owner approval or implementation evidence |
| UNVERIFIED | Evidence is absent or insufficient | Any positive conformance claim |

A passing result must identify the exact candidate SHA and the evidence boundary.

## 9. Project-specific application is deliberately excluded

The principles above are reusable. Their concrete implementation is not.

Examples that must remain in their own repositories:
- FM1UNE: exact fm1-base/Felucca input queues, app callback integration, CPU0/CPU1 ownership, pitch detection, audio ingress and physical key behavior.
- Moog Modeler 55: System 55-oriented engine, voice model, oscillator/filter contracts, M55 patch format, panel mappings and stereo acceptance.
- Roland S-760 × FM-1: sampler hierarchy, sample streaming/cache, ZIP/WAV validation, S7 SysEx and sample-slot safety.

These are not normative requirements for this interoperability repository. See the downstream placement register for links to the relevant project-owned documentation.

## 10. Provenance

This synthesis consolidates reusable engineering principles already present in:
- `docs/architecture.md`
- `docs/buffer-and-concurrency.md`
- `docs/transport-profiles.md`
- `docs/test-matrix.md`
- the cross-project research draft `docs/fm1-firmware-engineering-research-2026-12-27.md` on branch `docs/fm1-firmware-research-cross-project-2026-12-27`.

The research draft is a comparative engineering source, not a shared implementation baseline. Its project-specific M55 observations and numerical measurements are intentionally not copied into this generic contract.

No firmware, product code, shared header, parser, transport adapter, product test, release artifact or downstream repository was modified for this document.
