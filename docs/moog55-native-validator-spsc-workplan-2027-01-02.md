# Moog Modeler 55 — Native C11 validator and SPSC work package
**Date:** 2027-01-02  
**Repository owner:** `d5vnphr62h-lang/moog55`  
**Central tracking:** FM1-INTERSPECS, draft PR #19  
**Status:** Architecture research authorized by Control Room; integration not approved.

## Purpose and authority
This note cross-references the M55-native validator/SPSC investigation into the central interoperability and validation hub. It does not move M55 implementation into Interspecs, create a shared runtime dependency, authorize a product-repository write, change a checklist, approve a merge, or authorize firmware flashing.

The product implementation and product CI remain owned by `moog55`. Interspecs records cross-project methodology, test classification, evidence provenance and links to exact project evidence.

## Source handover
M55 work-package handover:
- Repository: `d5vnphr62h-lang/moog55`
- Document: `docs/design/M55_CONTROL_ROOM_HANDOVER_2027-01-02.md`
- Handover commit: `c8c0e0d2e1e665ae4bfb0dc8639147c5a38fade6`
- Branch: `test/m55-validator-spsc-tsan-2027-01-02`
- Main baseline cited by that handover: `d9aaad41b8e04cef414bef512988ea83ebb64688`

Control Room decision: continue architecture research; integration is not approved.

## Work packages

### A — Offline GCC 14.2.0
The Run 6 source bundle is integrity-checked but not yet executed on the offline GCC 14.2.0 host. Required evidence is an exact source identity, compiler identity/version, complete build commands and flags, raw logs, per-step exit codes, and a reproducible hash manifest. Keep strict C11 `-Werror`, O2 policy, ASan/UBSan policy, and TSan wrapper/baseline runs as separate tracks.

### B — Main acceptance gates G1–G3
Inspect and execute each gate against its exact intended commit. Report scope, source/contracts, exact commands, results and residual regression risk. Do not edit the three protected M55 checklists to manufacture a pass.

### C — FM-1 target evidence T1
Assess target atomic lock-free support, compiler/MCU guarantees, memory ordering, queue operation in actual firmware contexts, and bounded/non-blocking behavior for audio and MIDI. Distinguish host, simulator/cross-compile and physical FM-1 evidence. Without physical target evidence, T1 remains NOT VERIFIED.

### D — M55 SPSC architecture review
Review producer/consumer ownership, task/ISR/audio contexts, memory ordering, usable capacity, overflow, loss/recovery, initialization/reset, disconnect/panic behavior, and interaction with MIDI routing and DSP. Explicitly assess whether the actual producer topology is SPSC or requires separate per-source queues or a real MPSC design.

The source assignment supplied to this workbench was truncated after the source list began: it names USB-MIDI, BLE-MIDI and “Lokale FM…”. Do not infer the remaining source list; obtain the complete owner text before finalizing the producer topology. Likely candidate sources such as local keys, encoders or sequencer events must be treated as investigation prompts, not confirmed scope.

## Applicable central architecture rules
The existing central proposal `docs/buffer-and-concurrency.md` states:
- Prefer one SPSC ring per transport receive path.
- If multiple producers feed one queue, specify and review an actual MPSC algorithm; do not assume SPSC is safe for MPSC.
- C11 atomics are acceptable only after target compiler/MCU support and lock-free behavior are verified.
- If target atomics are unsuitable, document a platform-appropriate critical-section strategy.
- Document physical and usable capacity, index convention, overflow/loss counters and reset semantics.
- Validate public API pointers/lengths; reject oversized input before narrowing/copying.
- Use fixed bounded buffers; no heap allocation in ISR/audio callbacks.

The central validation architecture `docs/central-validation-architecture.md` defines L0–L5 evidence layers. A host test or cross-compile does not imply a physical FM-1 pass. Project CI remains authoritative for exact product commits; central catalogue entries index rather than replace project-local tests.

## Existing M55 host evidence — limited claims
- Policy Run 3: workflow run `53258471974`, artifact `18449921638`, ZIP SHA-256 `b46f8654220749f7b4f7b0826b7f9e1ea8a303606790118f0d35a811064ec99f`; O2 and ASan/UBSan build/run exit codes 0; policy test reports all tests passed.
- TSan Run 6: workflow run `53260622063`, artifact `18451015757`, ZIP SHA-256 `13680f12efe12057abe2db560088f5c91525522cffb55497471be51a9e803c1b`; wrapper and baseline SPSC both built with `-Werror`, zero warnings, run exit 0 and no TSan race report.
- Offline source bundle SHA-256: `503194bbd5b4b521c19f800058392b861050f6db09ced8ee3de08f1b33081248`; 9/9 files and their Git blob SHA-1/SHA-256 values were checked against manifest at source commit `0b00704e6f06ad994671b632d2babff4d7cda917`.

These are isolated host results. They do not prove offline GCC 14.2.0 execution, target lock-free behavior, audio callback suitability, physical MIDI transport or FM-1 hardware behavior.

## Protected status and restrictions
- M55 main baseline remains `d9aaad41b8e04cef414bef512988ea83ebb64688` as recorded in the handover.
- Protected checklist IDs remain untouched: `im_07cc0fa519881dba`, `im_60f61a26e958ae43`, `im_7598ba05f5484275`.
- H3 and G1–G3/H1/H2/T1 remain NOT VERIFIED until the relevant complete acceptance criteria are reviewed.
- No merge, flash, SAVE, persistent-bank write, or firmware release is authorized.

## Central catalogue treatment
This work package is a project-specific M55 architecture and validation activity. Interspecs may add cross-reference/catalogue rows only for reusable test methods or shared transport/concurrency contracts. M55 validator semantics, patch-graph policy, SPSC implementation and engine integration remain in `moog55`; central references must not imply shared implementation or conformance by FM1UNE/Roland.

## Control Room review requested
1. Confirm this work-package decomposition and the Interspecs/product ownership boundary.
2. Supply the complete truncated producer/source list for D.
3. Decide whether central catalogue additions are warranted after the project-local test inventory is reconciled.
4. Review evidence before any checklist status change or product integration decision.
