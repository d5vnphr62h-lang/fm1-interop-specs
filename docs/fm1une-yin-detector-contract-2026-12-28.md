# FM Tune / FM1UNE YIN detector — shared contract and evidence draft

Date: 2026-12-28
Status: **DRAFT / PROPOSAL / NOT IMPLEMENTED / NOT HARDWARE-VALIDATED**

Project-specific companion: [FM Tune YIN detector and PI32v2 audit](https://github.com/d5vnphr62h-lang/fm1une/blob/docs/yin-detector-audit-2026-12-28/docs/architecture/yin-detector-and-pi32v2-audit-2026-12-28.md).

This document defines a shared review and test-contract proposal. It is not a claim that FM Tune conforms, that the proposed algorithm has been implemented, or that any FM-1 hardware has been tested.

## 1. Purpose and applicability

Create a reproducible cross-language contract for pitch detection where a project has multiple implementations (for example portable C and browser JavaScript). Interspecs stores the reusable contract, fixture definitions and evidence rules. FM Tune/FM1UNE remains the owner of its product implementation and project-local tests.

This document is currently scoped to FM Tune/FM1UNE. It does not impose this detector on Moog Modeler 55, Roland S-760 × FM-1, or any other project.

## 2. Source provenance and snapshot boundary

The detailed source audit used the historical FM1UNE source snapshot:

- Repository: `d5vnphr62h-lang/fm1une`
- Audited source commit: `ba87602de2fe06dc4ab9ff8ef6550ba18f294b54`
- Repository `main` HEAD when this draft was prepared: `2035c11f2052770407b55ef7798ac24e2ec57fc4`
- Project audit branch: `docs/yin-detector-audit-2026-12-28`

The historical source SHA and current main SHA are not interchangeable. The findings below are pinned to the historical SHA unless explicitly described otherwise. Before using this contract to judge a candidate, inspect that exact candidate's source and update the evidence record.

## 3. Evidence classes

Use these labels consistently:

| Label | Meaning |
|---|---|
| SOURCE-OBSERVED | Directly visible in source at a named repository and exact commit. |
| BUILD-OBSERVED | Directly present in a captured build log or tool output. |
| CI-PROVEN | A named CI workflow passed on the exact candidate SHA; scope is limited to the jobs/tests actually run. |
| DERIVED | Arithmetic or logical consequence of source-observed values. |
| INDICATION | Plausible explanation that still needs discriminating evidence. |
| UNVERIFIED | Evidence has not been collected. |
| HARDWARE-PENDING | Requires a physical device/target measurement. |
| PROPOSAL | Suggested contract, fixture or remediation; not implemented. |

A test passing on host does not prove target integration, target timing, hardware audio behavior or firmware flashability. A compile-only target probe does not prove runtime behavior.

## 4. Owner-approved low-frequency design input

The FM Tune owner-approved design choice recorded for the project is Option B:

- frame size N = 2048;
- lower frequency target = 65 Hz;
- minimum-cycle criterion = 2.75;
- intended search range = 65–1000 Hz.

Arithmetic for a 65 Hz signal:

| Sample rate | Cycles in N=2048 | 2.75-cycle criterion |
|---:|---:|---|
| 48,000 Hz | 2.7733 | Pass |
| 44,100 Hz | 3.0180 | Pass |

These values are design inputs and arithmetic, not evidence that a detector passes the corresponding signal vectors.

The historical C source at `ba87602de2fe06dc4ab9ff8ef6550ba18f294b54` used a 3.5-cycle rejection guard. That conflicts with 65 Hz at N=2048 at both sample rates. At 48 kHz, 3.5 cycles in 2048 samples corresponds to approximately 82.03 Hz; at 44.1 kHz, approximately 75.37 Hz.

This is a documented source/acceptance conflict for that historical snapshot. Do not silently treat it as fixed.

## 5. Proposed normative contract outline — owner review required

The following is a contract skeleton, not a fully approved detector specification. Fields marked OPEN must be decided before the contract can be used as a pass/fail conformance standard.

### 5.1 Inputs and bounds

- Input: one finite mono sample frame.
- Proposed supported frame: N=2048 for the real-time adapter.
- Proposed supported sample rates: 44,100 and 48,000 Hz for the initial acceptance set.
- Search range: 65–1000 Hz.
- Minimum-cycle requirement: 2.75 cycles.
- OPEN: whether the lower-level offline detector may accept larger frames; if so, its independent memory and runtime limits.
- OPEN: exact handling of non-finite samples, denormals, DC offset, clipping and invalid sample rates.

### 5.2 Difference and CMND definitions

All implementations must compute the same mathematical difference function and cumulative mean normalized difference (CMND), with the same lag indexing and normalization origin.

Historical source review found a mismatch: C accumulated from lag 1, while JavaScript accumulated from minLag. The exact equations and indexing conventions must be written into a later contract revision before numerical parity can be judged.

### 5.3 Candidate selection and interpolation

All implementations must use the same:
- threshold/first-minimum or global-minimum selection rule;
- local-minimum traversal rule;
- tie-breaking rule;
- parabolic interpolation eligibility and boundary behavior;
- confidence/periodicity score and no-pitch outcome.

OPEN: owner selection of the canonical candidate policy and exact thresholds.

### 5.4 Voicing and RMS

The project acceptance matrix includes RMS fixtures at 0.0020, 0.0025 and 0.0030. The historical implementation used an RMS gate of 0.008.

Under that historical threshold, all three levels are below gate. This is a source-derived result, not a normative expected outcome. The contract must specify:
- RMS window and channel aggregation;
- gate threshold and any hysteresis;
- whether the three listed fixtures are expected unvoiced, transition, or voiced;
- behavior around the threshold and after silence/noise;
- whether the RMS gate runs before or after DC/noise conditioning.

Do not infer that the owner intends all three values to be voiced.

### 5.5 Return semantics

OPEN: define exact output fields, units, invalid-input behavior, no-pitch behavior, confidence bounds, and whether an unchanged prior estimate may ever be retained.

## 6. Historical implementation differences to test

At the audited historical source SHA:

| Dimension | C detector | JavaScript detector |
|---|---|---|
| Difference-loop stride | 1 | 4 |
| Accumulator type | double | JavaScript Number |
| CMND accumulation origin | lag 1 | minLag |
| Candidate selection | global minimum then early local minimum within best + 0.02 | first threshold crossing below 0.15, descend locally; fallback global minimum |
| Minimum-cycle rejection | 3.5 cycles | no equivalent guard observed |
| RMS gate | 0.008 | 0.008 |

The runtime adapter capped frames at 2048 and used caller-owned 1024-float difference and CMND workspaces. The WebPlayer worklet used 2048 analysis samples and 1024-element Float64Array workspaces.

For N=2048 at 48 kHz, source loop bounds imply approximately 966,780 C inner-loop operations and 242,064 JavaScript inner-loop operations. This is a source-derived iteration estimate only, not a benchmark.

The historical WASM export list did not include the YIN detector; the worklet ran its JS estimator and called shared WASM pitch guard/ratio and other DSP functions afterward. This is not numerical detector parity.

## 7. Proposed deterministic fixture matrix

The machine-readable initial fixture plan is in [`test-vectors/fm1une-yin-detector-fixtures-2026-12-28.json`](../test-vectors/fm1une-yin-detector-fixtures-2026-12-28.json).

Required initial cases:

- Frequencies: 65, 70, 92.5, 110, 220, 440 and 1000 Hz.
- Sample rates: 48,000 Hz and 44,100 Hz.
- Frame size: 2048 for real-time acceptance; add separate offline cases only if the product contract permits them.
- Include pure sine baseline, harmonic-rich fundamental, vibrato, DC offset, deterministic noise, transient contamination and silence.
- RMS: 0.0020, 0.0025, 0.0030 plus points immediately below/at/above the final owner-approved gate.
- Include invalid lengths, invalid rates, NaN/Inf, exact search boundaries and candidate-at-boundary cases.

Expected pitch tolerance, confidence tolerance, and expected voiced/unvoiced labels remain OPEN. The JSON manifest deliberately marks these as pending rather than inventing pass criteria.

## 8. Required C/JS parity evidence

A parity test must compare intermediate and final values at the same input frame and exact source revision:

1. Difference function values over the defined lag interval.
2. CMND values and normalization origin.
3. Candidate lag and candidate-selection path.
4. Interpolation offset and final lag.
5. Final frequency in Hz.
6. Voicing decision and confidence.
7. Invalid/no-pitch behavior.

The test must run the same deterministic input vectors through both implementations. Final-frequency-only comparisons are insufficient to localize a mismatch.

A Float32Array/float storage decision can be relevant to numerical parity but does not compensate for different loop strides, equations or candidate rules.

## 9. PI32v2 build diagnostic — separate issue, same project

The project-specific companion audit records a T0 link failure with an unresolved `__extendsfdf2` reference.

Evidence status:
- **BUILD-OBSERVED:** workflow run `52182689711`, job `161363668440`, logged an unresolved `__extendsfdf2` reference and a PI32v2 relocation failure.
- **SOURCE-OBSERVED:** at pinned `fm1-base` commit `ef33f45cd9ed0b999e897378cb549922cf6f0176`, the inspected no-BLE/no-WiFi path did not include the SDK compiler runtime through the observed `radio_units()` path.
- **INDICATION / NOT PROVEN:** missing runtime-library linkage may explain the helper reference. The exact archive symbol inventory and actual reference origin were not established.
- The captured artifact retained a loader ELF, not a successfully linked application ELF; it did not retain the failing object files or their symbol tables.

Required discriminating evidence: preserve the failing object, inspect undefined symbols, hash and inspect exact SDK runtime archives, capture the complete linker invocation, and verify the resulting app ELF. No workflow rerun or build change is authorized by this document.

## 10. Evidence register — initial entries

| ID | Finding | Evidence class | Exact scope | Limitation / next proof |
|---|---|---|---|---|
| YIN-SRC-001 | Historical C detector used 3.5-cycle guard | SOURCE-OBSERVED | FM1UNE `ba87602de2fe06dc4ab9ff8ef6550ba18f294b54` | Re-audit candidate SHA; compare to owner-approved 2.75-cycle input |
| YIN-MATH-001 | 65 Hz / N=2048 gives 2.7733 cycles at 48 kHz and 3.018 at 44.1 kHz | DERIVED | Arithmetic from fixed inputs | Does not prove detector output |
| YIN-CONTRACT-001 | Historical 3.5-cycle guard conflicts with 65 Hz / N=2048 | DERIVED | Historical C source plus approved design input | No fix or current-main conformance implied |
| YIN-PARITY-001 | Historical C and JS YIN paths differ in stride, CMND origin and candidate selection | SOURCE-OBSERVED | Historical C and worklet sources at audited SHA | No numerical parity result; exact candidate must be re-audited |
| YIN-TEST-001 | Existing inspected tests did not establish full YIN C/JS parity | SOURCE-OBSERVED | Historical test inventory | New deterministic same-input parity tests required |
| YIN-RMS-001 | 0.0020/0.0025/0.0030 are below historical 0.008 gate | DERIVED | Historical source threshold | Owner must set expected fixture labels |
| PI32-LINK-001 | `__extendsfdf2` unresolved during T0 app link | BUILD-OBSERVED | Workflow #52182689711 / job 161363668440 | Need failing object and exact symbol/archive evidence |
| PI32-LINK-002 | No-radio path omitted runtime archive through inspected `radio_units()` route | SOURCE-OBSERVED | `fm1-base` `ef33f45cd9ed0b999e897378cb549922cf6f0176` | Does not prove no other runtime linkage or archive contents |

## 11. Validation plan

Before a detector contract can be promoted from draft:

1. Owner resolves all OPEN contract fields.
2. Project implementation is re-audited at the exact candidate SHA.
3. C and JS deterministic vectors run with intermediate-value comparisons.
4. Native tests and WASM tests pass on the same candidate commit.
5. The project CI and CodeQL evidence identify the exact same candidate SHA.
6. Target compiler/link evidence is separately captured.
7. iPhone real-time performance and FM-1 hardware validation are recorded as separate evidence classes; neither is inferred from host CI.
8. The evidence register is updated with exact workflow IDs, SHA, test counts and explicit non-claims.

## 12. Governance

- Draft documentation and fixture metadata only.
- No FM1UNE production code or project test suite changed by this Interspecs document.
- No Moog or Roland source, tests, firmware, WebPlayer or documentation is changed by this project-scoped proposal.
- No merge, firmware flash, release, deployment or license change.
- The companion FM1UNE audit is independently maintained in its own documentation branch.
- Synchronizing later changes between repositories requires updating and reviewing both branches; there is no automatic propagation.
