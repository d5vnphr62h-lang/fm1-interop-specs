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


## 13. Newer candidate review — integrated YIN PR #54

A later source candidate was inspected after the initial historical audit. This addendum is deliberately separate so that the old `ba87602…` observations are not silently rewritten as if they described every branch.

### Exact candidate and CI evidence

- Repository: `d5vnphr62h-lang/fm1une`
- Draft PR: [#54 — Integration candidate: lag-bounded YIN C/JS parity](https://github.com/d5vnphr62h-lang/fm1une/pull/54)
- Candidate branch: `integration/pr51-pr53-2026-12-25`
- Exact candidate HEAD: `314686c12b51a46fef72e20b38cf05e47268963f`
- PR base: `feat/yin-lag-bounded-third-path` at `46e006ef471ea56dad2251ad722cc595c92d09c2`
- WebPlayer CI push run #868 / ID `51705649120`: **SUCCESS** on the exact candidate HEAD.
- Decimated YIN O2 benchmark run #28 / ID `51705649103`: **SUCCESS** on the exact candidate HEAD.
- CodeQL run #296 / ID `51705649093`: **SUCCESS** on the exact candidate HEAD.

These results establish the completion status of those GitHub workflows on that branch SHA. They do not establish that the candidate is merged, that it is current `main`, or that it has been built or run on physical FM-1/iPhone hardware. PR #54 remains Draft/open in the inspected snapshot.

### Two distinct detector paths exist in this candidate

**A. Active WebPlayer / portable C decimated path**

- Raw input frame: exactly 4096 mono float samples.
- Supported raw sample rates in the decimator: 44,100 and 48,000 Hz.
- Front end: 63-tap Blackman-windowed low-pass FIR, then factor-2 decimation.
- Detector frame: 2048 samples at 22,050 or 24,000 Hz.
- YIN core: fixed-overlap difference calculation, using `N - max_lag` sample pairs for each lag.
- Minimum-cycle guard: 3.5 cycles, evaluated in the decimated domain.
- C exposes this through `fm1_pitch_detect_yin_decimated()` and the portable runtime adapter.
- The active AudioWorklet performs the decimation and YIN calculations in JavaScript. The inspected WASM exports provide the pitch guard/ratio and other shared DSP operations; the active YIN calculation itself is not a WASM detector call.

At 65 Hz, the decimated 2048-sample frame contains:
- 6.0372 cycles at 22,050 Hz (44.1 kHz input);
- 5.5467 cycles at 24,000 Hz (48 kHz input).

Therefore the 3.5-cycle guard is compatible with this **4096-input-sample decimated candidate**. This does not contradict the earlier arithmetic for a direct 2048-sample frame at the original 44.1/48 kHz sample rate. They are different analysis-window architectures.

The raw 4096-sample window spans approximately 92.88 ms at 44.1 kHz or 85.33 ms at 48 kHz. This is a window duration, not a measured end-to-end latency or WCET.

### Active C/JavaScript parity coverage

The active-path parity test runs the same deterministic 4096-sample frames through the AudioWorklet's active `estimatePitch()` implementation and a native C vector tool. It compares:

- all 2048 decimated samples;
- difference and CMND arrays;
- input RMS and decimated RMS;
- voiced/unvoiced result;
- frequency estimate and confidence.

The inspected matrix includes 65 Hz, a 110 Hz dominant-harmonic case, noisy 220 Hz, 1000 Hz, RMS cases 0.0020/0.0025/0.0030, and a 15 kHz stop-band case, at both 44.1 and 48 kHz. The tests compare the C and JS values after Float32 normalization. This is meaningful host-side parity evidence for the tested vectors, not proof for all possible signals or target execution.

The branch test's expected labels are:
- RMS 0.0020: unvoiced/rejected;
- RMS 0.0025 and 0.0030: voiced for the specified 220 Hz sine fixture.

These are **candidate test expectations encoded in PR #54**, not a separately recorded owner-approved revision of the normative RMS contract. The active path applies an input RMS gate and then the detector applies its own gate to the decimated frame; the contract must preserve that distinction.

### B. Separate lag-bounded reference / benchmark path

PR #54 also combines work from PR #51 and PR #53:

- `fm1_pitch_detect_yin_lag_bounded()` uses full `N - lag` overlap per lag.
- PR #53 adds a standalone JavaScript mirror and C/JS intermediate parity tests for this lag-bounded algorithm.
- PR #53 explicitly keeps that JS helper out of active `estimatePitch()`; it is a reference/test path, not the active detector.
- The benchmark compares this full-overlap path with other implementations.

Do not conflate this lag-bounded reference path with the active fixed-overlap decimated detector. A parity result for one path does not prove parity or production selection of the other.

### Reconciliation with the owner-approved Option B input

There are now two materially different designs in the evidence:

| Property | Direct Option B design input | PR #54 active decimated candidate |
|---|---|---|
| Raw input frame | 2048 samples | 4096 samples |
| Detector frame | 2048 at original rate | 2048 after factor-2 decimation |
| 65 Hz cycles at 48 kHz input | 2.7733 | 5.5467 |
| 65 Hz cycles at 44.1 kHz input | 3.0180 | 6.0372 |
| Minimum-cycle rule | 2.75 | 3.5 |
| Front-end filter | Not specified by Option B | 63-tap FIR |
| Main trade-off | Shorter frame / lower analysis span | Longer raw frame / filtering and decimation |

The decimated candidate demonstrates a technically different way to preserve the 3.5-cycle guard while reaching 65 Hz. It does **not** implement the literal direct-2048 / 2.75-cycle Option B contract. The owner must decide whether Option B remains the intended product architecture or whether the 4096-input decimated design is an acceptable replacement/alternative. No decision is inferred here.

### Remaining open decisions and evidence gaps

1. Decide between direct 2048-sample Option B and the 4096-input decimated architecture; compare quality, update cadence, memory and target CPU using exact candidate evidence.
2. Confirm whether the 0.0025 RMS floor and the three candidate fixture labels are normative product requirements.
3. Select which algorithm is canonical for active production: fixed-overlap decimated YIN or the separate full-overlap lag-bounded path.
4. Specify decimator boundary behavior and frame-to-frame continuity. The inspected FIR implementation uses only in-range taps at the frame edges; parity confirms C/JS agreement, not that edge transients are inaudible or harmless.
5. Establish target RAM, WCET and callback scheduling on the verified FM-1 target. Host benchmark timings are not target measurements.
6. Establish iPhone Safari real-time performance and real recorded-vocal accuracy separately.
7. Confirm a real FM-1 application/HAL callsite. The portable adapter's presence is not target firmware integration.

### Evidence register additions

| ID | Finding | Evidence class | Exact scope | Limitation |
|---|---|---|---|---|
| YIN-CAND-001 | PR #54 contains an active 4096-input / factor-2 decimated detector path | SOURCE-OBSERVED | FM1UNE PR #54 HEAD `314686c12b51a46fef72e20b38cf05e47268963f` | Draft branch only; not merged or hardware-validated |
| YIN-CAND-002 | Active C and AudioWorklet paths are compared on decimated samples, difference/CMND, RMS and estimate outputs | SOURCE-OBSERVED | PR #54 active parity test | Only the deterministic fixtures in the test matrix |
| YIN-CAND-003 | WebPlayer CI, benchmark and CodeQL workflows succeeded on PR #54 exact HEAD | CI-PROVEN | Runs #51705649120, #51705649103, #51705649093 | Host/CI scope only; no target or physical hardware proof |
| YIN-CAND-004 | 65 Hz yields 5.5467/6.0372 cycles in the decimated 2048-frame domain | DERIVED | 24/22.05 kHz detector rates | Does not itself prove real-signal detection |
| YIN-CAND-005 | PR #53 lag-bounded JS mirror is separate from active AudioWorklet detector | SOURCE-OBSERVED | PR #54 integrated source; helper comment and call graph | Do not treat reference helper tests as active-path tests |
| YIN-ARCH-001 | Literal direct Option B and 4096-input decimated candidate are distinct architectures | DERIVED | Owner-approved Option B plus PR #54 source | Owner selection still required |


## 14. PR #54 follow-up inspection — memory, cadence, FIR edges and rate contract

This section records a second, narrower source inspection of the same exact PR #54 HEAD. It adds implementation observations; it does not change the owner-approved architecture decision.

### Exact source snapshot

- FM1UNE candidate: `314686c12b51a46fef72e20b38cf05e47268963f`
- `web-player/worklet/fm1-media-processor.js` blob: `bea250ff3fcafedff7de97210c93851e7e79e5da`
- `dsp-core/src/fm1_pitch_detect.c` blob: `849749ff12c75ae6fedffe21d5028c4f10d3f8e1`
- `dsp-core/include/fm1_pitch_detect.h` blob: `3694d460e29eb4c83eed52fe783355f15167bf20`
- `web-player/tests/yin-decimated-active-parity.test.mjs` blob: `7e9045a31cc00fcdcb465c34d91a25f0fd9df376`

### Worklet buffer accounting

The constructor allocates these pitch-analysis arrays:

| Buffer | Elements | Float32 bytes |
|---|---:|---:|
| Circular analysis buffer | 8192 | 32,768 |
| Analysis frame | 4096 | 16,384 |
| Decimated frame | 2048 | 8,192 |
| Difference scratch | 1024 | 4,096 |
| CMND scratch | 1024 | 4,096 |
| **Total** | **16,384** | **65,536 bytes / 64 KiB** |

This is a source-derived accounting of those five arrays only. It excludes the separate feedback buffer, WASM memory, processor/runtime overhead, other DSP state, and any host audio buffers. It is not a measurement of total WebPlayer memory or FM-1 target RAM.

The portable C decimator is allocation-free. Its documented caller-owned workspace is a 2048-float decimated frame plus two scratch arrays of at least 1024 floats each: 4096 floats, or 16 KiB, excluding the 4096-float input frame. Including a separately owned 4096-float input frame, the explicit input-plus-workspace footprint is 32 KiB. The actual firmware cost depends on caller ownership, buffer reuse, alignment and placement; no FM-1 target allocation was verified.

### Analysis window and update cadence

The active worklet sets:
- raw analysis window: 4096 samples;
- analysis hop: 2048 samples;
- circular input buffer: 8192 samples.

Derived durations:

| Rate | Window duration | Hop/update interval |
|---:|---:|---:|
| 44,100 Hz | 92.88 ms | 46.44 ms |
| 48,000 Hz | 85.33 ms | 42.67 ms |

The hop is the configured interval between analysis attempts once the window is filled; it is not end-to-end pitch latency. Window duration is not callback WCET. Actual reported pitch latency also depends on frame alignment, AudioWorklet scheduling, downstream guard/smoothing and output processing. No physical iPhone or FM-1 timing measurement is established here.

### FIR frame-edge behavior

Both C and JavaScript iterate all 63 taps but omit taps whose source index lies outside the current 4096-sample frame. There is no edge renormalization. This is equivalent to zero extension outside the frame, with a truncated effective impulse response near each edge. At the two edges, up to 31 raw input positions per side are affected; at factor-2 output spacing this covers up to 16 output samples per edge.

C/JS parity proves that both implementations apply the same boundary rule for the tested frames. It does not prove that the edge response is benign for transients, voiced onsets, frame-to-frame pitch stability or overlapping-window transitions. Add fixtures that place an onset, offset, impulse and voiced/unvoiced transition at multiple positions relative to the frame boundary, then compare consecutive overlapping frames and pitch/voicing state. Any proposed boundary normalization or padding change must be tested as a separate algorithm revision.

### Sample-rate contract asymmetry

The C API explicitly rejects any sample rate other than 44,100 or 48,000 Hz. The active JavaScript worklet derives the detector rate as `sampleRate / 2` and does not apply the same explicit 44.1/48 kHz whitelist in the inspected `estimatePitch()` path. The current active parity matrix runs only at 44,100 and 48,000 Hz.

Therefore:
- **SOURCE-OBSERVED:** C accepts only 44.1/48 kHz for this decimator.
- **SOURCE-OBSERVED:** active JS has no corresponding explicit whitelist in the inspected method.
- **UNVERIFIED:** parity and intended behavior at any other AudioContext sample rate.
- **PROPOSAL:** make the supported-rate contract explicit and identical across C and JS, or define and test a deliberate JS-only fallback. Do not silently assume all browser sample rates are supported by the portable C API.

### Required follow-up evidence

1. Measure actual target RAM with the real firmware caller and linker map; include peak stack and static workspace ownership.
2. Measure detector WCET and scheduling margin at the supported target clock, not from host benchmark timing.
3. Record iPhone Safari AudioWorklet CPU/load and end-to-end pitch response at 44.1/48 kHz.
4. Add edge-positioned transient and overlapping-frame continuity fixtures.
5. Define and enforce one shared sample-rate acceptance contract.
6. Keep these measurements separate from the direct Option B baseline until the owner explicitly revises the architecture decision.


## 15. Portable firmware adapter call-path audit — PR #54 candidate

This section distinguishes a host-tested portable adapter entry point from a hardware audio callsite. It does not promote the decimated candidate to the normative detector architecture.

### Exact source snapshot

Repository: `d5vnphr62h-lang/fm1une`, candidate HEAD `314686c12b51a46fef72e20b38cf05e47268963f`.

- `firmware/portable/fm1_firmware_runtime.c`, blob `a2e4c6b4d5bffa1e899be44f0280f1a28a52a53d`.
- `firmware/portable/fm1_firmware_runtime.h`, blob `73d3007da0ec62e0981c408ff58b8890609ad5e3`.
- `firmware/tests/test_fm1_firmware_runtime.c`, blob `76662401d097d14d6a862a92885a4313b9c2b1d0`.
- `firmware/portable/fm1_audio_input.c`, blob `262d1539d277624c9abbf3becbcb7dfe3d1cf705`.
- `firmware/portable/fm1_audio_input.h`, blob `b853931ef2873a81948632320ad73237e785affe`.
- `firmware/tests/test_fm1_audio_input.c`, blob `60fcac9cd7a55889e02d683c09b8a9ffdf79037e`.
- `firmware/README.md`, blob `0fef29a0231b9d82a842581d732a1cdfb87f4cf7`.
- `Makefile`, blob `21c3c782e1f8cb4adc6e64477a1208eb6ac83650`.

### Adapter API — SOURCE-OBSERVED

The portable runtime exposes two distinct detector wrappers:

- `fm1_fw_runtime_detect_pitch()`: direct YIN, rejects input counts above 2048, uses the caller's `difference` and `cmnd` arrays.
- `fm1_fw_runtime_detect_pitch_decimated()`: forwards the input frame to `fm1_pitch_detect_yin_decimated()`, passing the caller's `decimated`, `difference` and `cmnd` workspace arrays.

The workspace type contains:
- `decimated[2048]`;
- `difference[1024]`;
- `cmnd[1024]`.

The header documents 16 KiB total workspace and explicitly instructs callers to place it in static/BSS memory or a dedicated audio arena, not on a small realtime callback stack.

The runtime struct itself does not embed this workspace. The caller must own its lifetime, placement, concurrency policy and reuse. The wrapper checks that runtime and workspace pointers are non-null; the detector calculation itself is delegated to the DSP core.

### Host adapter test — SOURCE-OBSERVED

`firmware/tests/test_fm1_firmware_runtime.c` declares `static Fm1PitchDetectWorkspace pitch_workspace` and exercises:
- direct 2048-sample detection at 220 Hz;
- rejection of a 4096-sample frame by the direct adapter;
- decimated 4096-sample 65 Hz frames at both 44.1 and 48 kHz;
- expected voiced state and frequency tolerance.

The Makefile includes this test in the native `make test` target and links the portable runtime, detector and supporting DSP sources. This establishes a host-side adapter test path in the candidate source. The inspected CI results remain scoped to their named workflows and exact commit.

The test's static workspace is a host test allocation choice. It does not establish that a future target places the workspace in BSS, that the target linker map has sufficient RAM, or that concurrent access is safe.

### Audio input abstraction — SOURCE-OBSERVED

`fm1_audio_input.c/.h` implement a control-plane input-session model:
- source and format validation;
- start/stop/configure state;
- generation and discontinuity counters;
- dropped-block accounting;
- immutable session snapshot creation.

The header explicitly says the object is not thread-safe and requires serialized control-plane mutation with an immutable snapshot for the realtime audio thread. It also says `FM1_AUDIO_SOURCE_FM1_USB_HOST` is reserved/unvalidated and that configure rejects it until exact board/SDK capability is demonstrated.

No pitch-detector call appears in this audio-input module. The audio-input abstraction and pitch-runtime wrapper are therefore separate portable pieces in the inspected source; an integration callsite between them was not established.

### Hardware integration boundary — SOURCE-OBSERVED / UNVERIFIED

The candidate `firmware/README.md` states that the repository has a host-buildable portable adapter scaffold but no vendor FM-1 target, hardware HAL or flashable firmware image. It also describes the F0 hardware fact sheet as a blocking gate.

Accordingly, evidence supports the following ladder:

| Layer | Evidence status | What is established |
|---|---|---|
| DSP decimator and YIN C function | SOURCE-OBSERVED | Implementation exists in portable DSP source |
| Portable runtime wrapper | SOURCE-OBSERVED | Adapter exposes direct and decimated entry points |
| Native runtime test | SOURCE-OBSERVED | Host test invokes decimated adapter at 65 Hz / 44.1 and 48 kHz |
| Actual target caller / audio DMA integration | UNVERIFIED | No vendor HAL or hardware callsite established |
| Target RAM/linker map/WCET | HARDWARE-PENDING | No exact target build/measurement |
| Physical FM-1 audio-to-detector-to-correction path | HARDWARE-PENDING | No hardware validation |

Do not describe the adapter test as firmware integration or target validation.

### Required next evidence

1. Identify the exact vendor audio callback/DMA owner only after the hardware revision, SDK and ABI are verified.
2. Define ownership and lifetime for the 4096-sample input frame and 16 KiB detector workspace; prove no stack placement and no concurrent mutation.
3. Connect the audio session's immutable format snapshot to a bounded audio processing path without control-plane access from the callback.
4. Define mono downmix/channel policy, block assembly, overlap/hop scheduling, discontinuity reset and stop/restart semantics.
5. Demonstrate the complete path on the exact target with linker map, peak RAM/stack, WCET and callback deadline margin.
6. Keep target bring-up and flashing behind separate owner approval and the established rollback gate.

No target integration, production code change, firmware flash or hardware mutation is authorized by this audit.
