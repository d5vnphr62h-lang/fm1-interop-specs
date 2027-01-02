# Existing project test inventory

**Status: Initial repository-source inventory — not a claim that every listed test has just been executed.**
**Inventory date:** 2026-12-27.
**Repositories inspected:** `fm1-interop-specs`, `fm1une`, `moog55`, `rs760-for-fm1`.

Exact source snapshots used for the three product source reviews:
- FM1UNE `main`: `796fe6083d746f2aca02d141c886bba8e4957194`
- Moog Modeler 55 `main`: `1d26a9df839d86fc3f7d576098d504b62ca99c76`
- Roland S-760 × FM-1 `main`: `04d502291ac5858332b512bccf198064a9c63f97`

The machine-readable catalogue's `runner_project` identifies where each existing command is actually executed; `projects` lists the consumers/scope and must not be interpreted as proof that every listed project ran the central command. Every `source_paths` entry is repository-qualified as `repository:path`, including central review documents referenced by project-local catalogue entries.

## 1. Executive summary

The projects already contain substantial tests, but they test different layers and have different evidence quality. The main overlap is at MIDI transport/routing and host compatibility. DSP, sampler storage and product mapping remain project-specific.

| Project | Existing automated coverage observed | Manual/hardware coverage | Centralization decision |
|---|---|---|---|
| FM1-INTERSPECS | SysEx v0.2/v0.3 fixture validation; logical MIDI 1.0; USB/BLE transport fixtures; encoder golden vectors; Python unit tests | USB/BLE host run sheet, all physical rows NOT RUN | Own generic protocol and transport fixtures; become campaign index |
| FM1UNE | Native C DSP tests; WASM parity; WebPlayer F0/monitor/diagnostic/feature parity tests; firmware runtime adapter tests; CI and CodeQL workflows | USB/BLE/DAW/browser/hardware validation remains separate | Keep DSP and WebPlayer implementation tests local; link to shared transport/platform campaigns |
| Moog Modeler 55 | C/JS engine and parity; patches; transport/sequencer; FM1LINK, integration and autoselect; headless UI; sanitizer and performance checks | Device/browser matrix includes sound, controls, USB/BLE and mapping; documented manual matrix is unfilled | Keep engine/UI tests local; share generic transport test method; preserve Moog/RemoteFM1/stock-FM1 profile distinctions |
| Roland S-760 × FM-1 | Strict C99 PCM, key-state, audio-command, sample-page, format tests; sample pack Python tests; benchmarks; ASan/UBSan; PI32v2 compile smoke | Browser layout test; hardware and target-specific validation separate | Keep sampler/parser/PCM and target-build tests local; share MIDI/transport/routing and campaign evidence only where relevant |

## 2. FM1-INTERSPECS

### Existing test assets
- SysEx v0.2 core fixtures and schema, historical only.
- SysEx v0.2 stream fixtures and schema.
- SysEx v0.3 scenario fixtures, schema and replay validator.
- Logical MIDI 1.0 event vectors and validator.
- USB-MIDI and BLE-MIDI transport fixtures and bounded decoder/encoder helpers.
- MIDI transport encoder golden vectors and JSON Schema.
- Python unit tests for MIDI fixture validators and transport boundaries.
- GitHub Actions schema/catalogue workflow.
- `docs/host-validation-run-sheet.md` for physical USB/BLE campaigns.

### Existing evidence known from PR #18
- Workflow run #52032258120 passed on code/test commit `8ec378fd657f1c4280e7eb3c42c1e1577105f599`.
- 12/12 encoder golden vectors and 81/81 Python unit tests passed.
- Additional fixture checks: 12 catalogue, 8 stream, 22 v0.3 scenarios, 14 logical MIDI vectors, 7 USB and 9 BLE transport fixtures.
- Latest PR #18 documentation head at inventory time: `77bd48adaaafa49b9297bcdd23a53f3ace1da1a6`.
- Evidence is HOST-CI fixture evidence only. No physical FM-1 USB/BLE or DAW interoperability is established.

### Gaps
- No production transport implementation is tested in Interspecs.
- No actual GATT discovery or MTU negotiation is performed by fixture CI.
- No real host port enumeration or bidirectional physical MIDI test.
- No project mapping test is generic by design.

## 3. FM1UNE

### Existing test assets
- `dsp-core/tests/`: dynamics, EQ, pitch, pitch shifter, sequence, WASM and reference-vector tests.
- `firmware/tests/test_fm1_firmware_runtime.c`: native firmware-runtime adapter coverage.
- `web-player/tests/`: `wasm-parity.test.mjs`, `f0-detector.test.mjs`, `diag-console.test.mjs`, `feature-parity.test.mjs`.
- CI includes browser syntax checks, preset-bank schema validation, native C/WASM build, ASan/UBSan, WASM parity and WebPlayer behavior tests.
- A separate FM1U CI workflow exists; workflow overlap should be reviewed before any CI consolidation.
- `docs/MIDI_PROTOCOL.md` documents a provisional CC map; `web-player/app.js` implements a browser MIDI path with first-output/all-input selection.
- Source review: `docs/fm1une-midi-adapter-source-review.md`. No dedicated MIDI adapter test file or browser Web MIDI integration test was found; the central catalogue records this as DOCUMENTED-ONLY.
- `docs/FEATURE_PARITY.md` distinguishes shared C/WASM/firmware-adapter DSP from web-only and unverified hardware behavior.

### Mapping/compatibility caveats
- The documented CC mapping is project proposal v0, not stock FM-1 firmware behavior. The app source additionally declares CC 30–37, while the protocol table stops at CC 30; reconcile this before treating the document as a complete normative map.
- The browser prototype automatically binds all inputs and chooses the first output; it has no port chooser or robust multi-source arbitration.
- Channel 1 is the browser prototype's supported channel in that document.
- CC 26 and CC 30 are proposed only; some control metadata does not yet correspond to an implemented audio stage.
- USB/BLE/host interoperability is a separate platform/hardware evidence class.
- The WebPlayer and native firmware adapter share selected DSP primitives; this does not prove a flashable FM-1 firmware target.

### Centralization
- Shared: MIDI message semantics, transport framing, generic port lifecycle/echo/reconnect procedures and platform capability evidence.
- Local: DSP numerical correctness, native/WASM parity, AudioWorklet behavior, WebPlayer feature parity and FM1UNE CC-to-parameter semantics.
- Conditional: actual FM-1 key/control mapping only for the exact firmware profile and captured device behavior.

## 4. Moog Modeler 55

### Existing test assets
- `tests/run_all.sh` orchestrates legacy C regression, filter stability, voice stealing, JS/C parity, engine behavior, performance, patch library, transport, FM1LINK, integration, autoselect and optional headless Chromium UI smoke.
- `engine-c/` and `dsp-c/` have native C regression and SPSC thread tests; engine-c module-specific tests exist.
- CI rebuilds the standalone player and verifies the committed bundle, then runs the complete host suite.
- `feedback/TEST_MATRIX.md` defines a manual device/browser matrix for audio, keys, rotation, controls, MIDI, FM-1 keys, buttons, encoders and master control. Its rows are a procedure, not evidence unless populated.
- `docs/FM1_MIDI_TWOWAY_BLE.md` documents USB/BLE, platform distinctions, port selection, MIDI OUT, stock MIDI vs RemoteFM1 profile and known limitations.
- `docs/FM1_VS_M55_MAPPING.md` describes the FM-1 control-to-M55 mapping.

### Mapping/compatibility caveats
- Stock FM-1 V16, FM1 Open V14 and RemoteFM1 custom firmware are distinct profiles.
- RemoteFM1's key/button/encoder map must not be applied to stock V16 without raw-message evidence.
- Web MIDI transport names do not reliably identify USB versus BLE.
- iOS Safari is not equivalent to native CoreMIDI access.
- Project routing/Note ownership and profile-specific decoding remain Moog implementation tests.

### Centralization
- Shared: generic MIDI transport vectors, host API capability checks, test methodology for bidirectional MIDI, disconnect/reconnect, echo and duplicate detection.
- Local: M55 engine, patch graph, sequencer, FM1LINK profile decoder, control-to-M55 mapping and app-specific UI.
- Conditional: mapping capture and hardware profile validation.

## 5. Roland S-760 × FM-1

### Existing test assets
- `tests/run_s760_pcm_tests.sh`: strict C99 host test runner.
- Tests cover PCM, key state, audio command queue, format and sample-page behavior.
- `tests/test_s760_sample_pack.py`: sample-pack/archive/manifest and bounded slot-image validation.
- `tests/run_pcm_benchmark.sh` and `tests/s760_pcm_bench.c`: deterministic host benchmark.
- CI runs strict C99 tests, benchmark and ASan/UBSan.
- Separate PI32v2 compile smoke workflow.
- Browser responsive layout smoke test.

### Gaps and project-specific behavior
- `tests/README.md` specifies parser/extraction tests for image headers, malformed bounds, directory/allocation integrity, object hierarchy, sample references, payload bounds/checksums, encoding, sample rate, bit depth, channels, key/velocity zones, loop points, stereo pairing and deterministic extraction.
- These sampler-format and hierarchy tests are not generic MIDI tests.
- The central hub can index them and link to project CI, but must not claim they are implemented unless a corresponding test file and workflow prove it.
- MIDI queue and key-routing tests are project-local. Source review confirms captured Note On/Off ownership, forced release, inbound note consumption without thru echo, and mocked queue-pressure cases. See `docs/rs760-midi-key-routing-source-review.md`; none of this is physical USB/BLE evidence.
- The PI32v2 queue probe is a compile/lowering probe, not a hardware atomicity proof.

## 6. Cross-project overlap

| Capability | Shared test method? | Project-specific tests still required |
|---|---|---|
| MIDI 1.0 event semantics | Yes | Each adapter's event normalization |
| USB-MIDI packet framing | Yes | Actual endpoint/port and device integration |
| BLE-MIDI framing/GATT limits | Yes | OS BLE-MIDI stack and physical GATT behavior |
| MIDI mapping methodology | Yes | Each project's mapping table, profile and actual message capture |
| Port selection / routing direction | Partly | App-specific port state and routing code |
| Echo prevention / duplicate events | Method shared | Project-specific route ownership and lifecycle |
| Disconnect/reconnect | Procedure shared | Adapter cleanup and project state recovery |
| SysEx byte transport | Yes, bounded profiles | Project-specific SysEx semantics and transaction state |
| DSP parity / audio output | No | Each project's engine and host integration |
| Web UI layout and controls | No | Each project's UI and target screen |
| Sampler file formats / sample packing | No | Roland-specific parser and sample packer |
| FM-1 physical behavior | Test method shared | Exact firmware/hardware profile per project |

## 7. Inventory limitations and follow-up

This is an initial source-tree inventory, not an exhaustive audit of every test function or every historical PR. Test execution status must be taken from CI on the exact current commit or an actual run record. Next inventory pass should:
1. record current main and active PR head SHAs for all four repositories;
2. enumerate each test file/function and the workflow that executes it;
3. identify duplicate or stale workflows;
4. map each test to a requirement and central/proprietary boundary;
5. separate automated, manual, documented-only, and missing tests;
6. identify test suites that can be invoked locally without FM-1 and those requiring a real host/device.


## 8. Exact test-file and workflow mapping (source-tree pass)

This pass inspected the current `main` tree and the workflow commands for each product repository. These are source mappings, not claims that the current main branch CI was re-run in this inventory pass.

### FM1UNE — `d5vnphr62h-lang/fm1une`

| Test area | Exact source files | Workflow / command | Evidence boundary |
|---|---|---|---|
| DSP C tests | `dsp-core/tests/test_fm1_dynamics.c`, `test_fm1_eq.c`, `test_fm1_pitch.c`, `test_fm1_pitch_shifter.c`, `test_fm1_sequence.c`, `test_fm1_wasm.c` | `.github/workflows/ci.yml`: `make clean test wasm` | Native C and WASM build/test; no FM-1 physical DSP evidence |
| WASM parity | `web-player/tests/wasm-parity.test.mjs` | `node --test web-player/tests/wasm-parity.test.mjs` | C/WASM fixture parity |
| F0/monitor/record-bus safety | `web-player/tests/f0-detector.test.mjs` | `node --test web-player/tests/f0-detector.test.mjs` | WebPlayer behavior only |
| Diagnostics | `web-player/tests/diag-console.test.mjs` | `node --test web-player/tests/diag-console.test.mjs` | Diagnostic validator/UI behavior |
| Feature parity | `web-player/tests/feature-parity.test.mjs` | `node --test web-player/tests/feature-parity.test.mjs` | Declared WebPlayer feature parity contract |
| Firmware runtime adapter | `firmware/tests/test_fm1_firmware_runtime.c` | Invoked by the Makefile `test` target; primary CI runs `make clean test wasm` | Host-test evidence through FM1UNE CI; not physical firmware or MIDI transport validation |

Two workflows overlap: `.github/workflows/ci.yml` and `.github/workflows/fm1u-ci.yml`. The latter repeats syntax, native/WASM and selected WebPlayer tests but omits preset schema, sanitizer and diagnostics checks. Consolidation is not proposed here; it needs separate owner review.

### Moog Modeler 55 — `d5vnphr62h-lang/moog55`

| Test area | Exact source files | Workflow / command | Evidence boundary |
|---|---|---|---|
| Full host suite | `tests/run_all.sh` | `.github/workflows/ci.yml`: `sh tests/run_all.sh` | Full project host suite; not physical FM-1 validation |
| Engine / parity | `tests/engine.test.js`, `tests/parity.js`, `tests/parity_v2.js`, `tests/parity_v3.js`, `tests/fidelity.js` | Invoked by `tests/run_all.sh` | M55 C/JS engine behavior and parity |
| Filter / voice / performance | `tests/c_filter_stability.c`, `tests/c_voice_steal.c`, `tests/c_perf.c` | Invoked by `tests/run_all.sh` | Engine stability and host benchmark |
| Patch / transport | `tests/patches.test.js`, `tests/transport.test.js` | Invoked by `tests/run_all.sh` | M55 patch and transport semantics |
| FM1LINK profile / routing | `tests/fm1link.test.js`, `tests/fm1link.integration.test.js`, `tests/fm1link.autoselect.test.js` | Invoked by `tests/run_all.sh` | Host-side adapter/profile tests; not physical USB/BLE proof |
| UI smoke | `tests/ui_smoke.py` | Optional/headless path within suite; exact CI environment dependency to be checked | Browser UI smoke only |

### Roland S-760 × FM-1 — `d5vnphr62h-lang/rs760-for-fm1`

| Test area | Exact source files | Workflow / command | Evidence boundary |
|---|---|---|---|
| PCM, key-state, app-key, format, audio command and sample page | `tests/s760_pcm_test.c`, `s760_key_state_test.c`, `s760_app_key_test.c`, `s760_format_test.c`, `s760_audio_cmd_test.c`, `s760_sample_page_test.c` | `.github/workflows/s760-pcm-host-tests.yml`: `sh tests/run_s760_pcm_tests.sh` | Strict C99 host tests |
| Sample pack validation | `tests/test_s760_sample_pack.py` | Invoked by `tests/run_s760_pcm_tests.sh` | Python archive/manifest/slot-image validation |
| Deterministic PCM benchmark | `tests/s760_pcm_bench.c`, `tests/run_pcm_benchmark.sh` | `.github/workflows/s760-pcm-host-tests.yml`: `sh tests/run_pcm_benchmark.sh` | Host benchmark only; not target timing |
| Sanitizers | PCM, key-state and app-key C tests | Same host workflow, ASan/UBSan commands | Host memory/undefined-behavior checks |
| PI32v2 target compile/link smoke | `tests/s760_midi_queue_target_probe.c`, `tests/s760_pcm_link_probe.c`, `tests/s760_audio_cmd_link_probe.c`, target workflow source | `.github/workflows/s760-pi32v2-compile-smoke.yml` | Toolchain/compile/link evidence; not physical device execution |
| Browser layout | `tests/browser/s760_responsive_layout.py` | Separate browser smoke path; exact CI workflow invocation not confirmed in inspected workflow files | Layout only |

### Inventory corrections and confidence

- The FM1UNE firmware runtime host test is included through the Makefile `test` target, and the primary CI workflow invokes `make clean test wasm`. This establishes project host-CI coverage only; it does not establish physical firmware, USB/BLE transport or hardware conformance.
- FM1UNE has two overlapping WebPlayer CI workflows. They are inventoried separately, not silently merged.
- Moog's FM1LINK tests are implementation-specific host tests and do not prove physical MIDI port enumeration or transport behavior.
- Roland's PI32v2 compile/link smoke is distinct from host C99 tests and from hardware execution.
- Project CI status must always be queried for the exact commit being evaluated; this source inventory is not a live green-status report.

### Exact source-snapshot workflow evidence (read-only check)

| Project source snapshot | Workflow evidence on that exact SHA | Interpretation |
|---|---|---|
| FM1UNE `796fe6083d746f2aca02d141c886bba8e4957194` | FM1U WebPlayer CI [#50419686480](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/50419686480) PASS; CodeQL [#50795002396](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/50795002396) PASS | Project CI and CodeQL were green on this source snapshot. |
| Moog `1d26a9df839d86fc3f7d576098d504b62ca99c76` | M55 host validation [#50945146604](https://github.com/d5vnphr62h-lang/moog55/actions/runs/50945146604) PASS | Project host CI was green on this source snapshot. |
| Roland S-760 `04d502291ac5858332b512bccf198064a9c63f97` | Deployment workflow [#52134384147](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/52134384147) PASS; no host-test or PI32v2 workflow run was returned for this exact `main` SHA | Deployment success is not host-test or target-compile evidence. Those test classes remain unverified on this exact main snapshot. |

These are historical exact-SHA workflow observations, not live status claims and not physical hardware evidence.


A final path-resolution check verified **97/97 repository-qualified `source_paths`** against the exact four source snapshots recorded above. This establishes that the listed paths exist at those commits; it does not establish that every path is compiled/executed by a workflow or that every downstream suite is currently green.


## 9. Moog WebPlayer-to-firmware parity review and cross-project transfer (2026-12-27)

A separate source audit was performed against Moog PR #150 candidate HEAD \`373528928e3bdb6e2ca0eb0918e711fe61a0dc7f\`, not the older Moog \`main\` snapshot listed at the top of this inventory. See [Moog WebPlayer/firmware parity post-mortem](moog55-webplayer-firmware-parity-review-2026-12-27.md).

### Moog source findings

- The WebPlayer has a full 1200×675 FM-1 chassis, a 240×240 TFT canvas, context-sensitive software knobs, MIDI Learn and a separate RemoteFM1 profile.
- The firmware is a separate C UI/control implementation. Its \`draw()\` uses the 240×240 framebuffer but shows a compact text/status/parameter editor, not the WebPlayer's complete chassis and feature context.
- Firmware K1–K4 patch editing is gated by EDIT; when EDIT is disabled the app drains encoder deltas.
- Firmware inbound parameter CC is fixed to channel 16 / CC40–54. The outbound panel encoder map CC16–22 and outbound MASTER CC7/39 are different directions/contracts. Generic controller CCs are not automatically learned by this firmware candidate.
- The target manifest compiles the M55 C engine and modules; host logs show module-specific tests. This proves build/test integration at those layers, not feature discoverability or physical sound/control behavior.
- Exact evidence: host validation [#1003](https://github.com/d5vnphr62h-lang/moog55/actions/runs/52026453905) PASS on candidate SHA; target package [#212](https://github.com/d5vnphr62h-lang/moog55/actions/runs/52026448833) target job PASS but FM1Kit audit job cancelled; separate FM1Kit audit [#214](https://github.com/d5vnphr62h-lang/moog55/actions/runs/52032461281) PASS for the byte-identical package SHA recorded in the parity review. None of these is physical FM-1 UI/audio/MIDI acceptance.
- Moog PR #150 remains Draft/HOLD. The exact flashed package used in the owner's report has not been identified by binary hash in this review.

### Cross-project transfer

- **FM Tune:** Draft PR #24 already defines the essential parity rule: every WebPlayer-visible feature needs a named firmware access route or an explicit HOST REQUIRED / NOT IMPLEMENTED / HARDWARE NOT VERIFIED state. Draft PR #23 explicitly excludes M55 DSP, preset-bank decisions and CC40–54/channel-16 assignments. Keep FM Tune's own channel-1 protocol, learned CC profiles, shared C/WASM parameter model and F0–F8 gates.
- **Roland S-760:** Draft PR #29 already adopts the fixed 1200×675 chassis, central 240×240 TFT, full physical control geometry and rotate/scale viewport approach, with host geometry checks. Keep Roland's object/sample model and control mapping independent of Moog. Host geometry checks do not prove physical TFT scaling or encoder behavior.
- **All projects:** a compiled module is not necessarily exposed by a control route; a mapped control is not proof of DSP state change; a passing host test is not a physical audio/control pass. Test each edge from input event through canonical parameter state and DSP handoff to visible/audible feedback.

### New proposed catalogue methods

- \`CONTROL-001\`: project-specific encoder/external MIDI CC → named parameter → DSP/state/UI feedback, including exact mapping and echo boundaries.
- \`UI-002\`: project-specific full-screen layout and firmware feature discoverability, including chassis fit, TFT content, visible knob labels/values and explicit unavailable states.

Both are PROPOSED methods only. They do not define common CC assignments or shared UI code. The exact project implementation tests remain in FM1UNE, Moog and Roland repositories.


## Control and display acceptance follow-up

The central `CONTROL-001` and `UI-002` methods are expanded in [project-control-display-acceptance-matrix.md](project-control-display-acceptance-matrix.md). Treat the project-local sub-IDs as proposed acceptance criteria until each owning repository adopts and executes them. The matrix explicitly separates feature discovery, control routing, state mutation, DSP/runtime handoff, operator feedback and physical output.


## M55 current native FM-1 candidate — 2026-12-28 update

This dated record supplements, and does not rewrite, the historical main and PR #150 evidence snapshots above.

- Candidate: Moog Modeler 55 PR #163, Draft/HOLD, exact HEAD 2cac52e8f04b13afb2f4336f97abd450e0bdc771.
- Stack: PR #163 is based on the PR #150 candidate branch. The candidate branch also contains the separate 2026-12-28 Model 952 retrigger research-document update; that documentation change does not alter the PR #163 source package.
- Exact fm1-base pin for the PR #163 target package: e635cda7a27e30d6d20876a5ae2eefac511e4705.
- Target package: 616,895 bytes; SHA-256 3639a2703831460f8e986587f7fdb9f142329aca0aebdbfcbc3020df0ef00391.
- Host validation run [#52343193408](https://github.com/d5vnphr62h-lang/moog55/actions/runs/52343193408): PASS on the exact PR #163 head.
- Target package run [#52343193467](https://github.com/d5vnphr62h-lang/moog55/actions/runs/52343193467): target job PASS and produced the package above. The FM1Kit static package/recovery audit job 161912925778 is still QUEUED at the time of this update; therefore the complete package-audit gate is NOT YET PROVEN.
- This is target build and host CI evidence only. It does not prove physical FM-1 runtime, PI32v2 callback WCET, encoder mapping, USB/BLE disconnect behaviour or hardware audio.

Keep the older PR #150 SHA 373528928e3bdb6e2ca0eb0918e711fe61a0dc7f and package SHA a9fad1149838d81b1d14a9e0f40fc93690bd1685371899603f11ad0e60ebb5d9 as historical evidence for that earlier candidate; do not silently relabel those runs as PR #163 evidence.


## Moog55 PR #165 — 952-inspired mono controller / pitch-only handoff (2026-12-28)

**Project:** `d5vnphr62h-lang/moog55`  
**PR:** [#165 — Add bounded 952-inspired mono retrigger controller](https://github.com/d5vnphr62h-lang/moog55/pull/165) (Draft, stacked on PR #163)  
**Exact head:** `cb5c1a568ba79fda11b37b8fd6b179dce8cd79ce)

### Host evidence

- Host validation run #1163: PASS on exact head.
- User-patch persistence / pinned fm1-base storage run #79: PASS on exact head.
- Canonical C regression suite includes:
  - P1-1 `test_911_mid_decay_note_off()`
  - P1-1 `test_911_decay_end_without_gate_state_injection()`
  - Seven `m55_952_ctrl` tests: OFF no-op, LOW/HIGH/LAST priority, retrigger rules, active 911 retrigger, source/channel CC123 isolation, disconnect recovery, capacity/duplicate ownership.
  - Mono `M55_EVT_NOTE_PITCH` regression verifying active pitch changes while gate and 911 SUSTAIN state remain intact.
- The focused 911 and 952 test binaries are also run with AddressSanitizer and UndefinedBehaviorSanitizer; both passed on the exact head.

### Target evidence

- PI32v2 target package run #290: target build PASS on exact head.
- Package size: 616,895 bytes.
- Package SHA-256: `223e28a1ebc15cb37036327fa65396328fe0a94b20721b1543f4d6be4a8ace69`.
- Image: 181,236 B; RAM `.data+.bss`: 40,204 / 98,304 B; RAM code: 3,752 / 32,768 B; pool: 227,672 / 344,064 B.
- FM1Kit static package/recovery audit is still queued; full target audit is not yet complete.

### Scope and evidence limits

- The target package includes the engine's additive `M55_EVT_NOTE_PITCH` event, which changes mono pitch without dropping gate or creating a retrigger.
- The standalone `m55_952_ctrl.c` helper is host-tested but is not yet linked into the app firmware. App/MIDI adapter integration and the opt-in configuration surface remain open.
- No physical FM-1 validation, PI32v2 WCET measurement or firmware flash is claimed.
- Owner-approved defaults for `M55_952_MONO_RETRIG`: LOW + ANY_NEW_KEY. All 13 factory patches remain OFF; `poly_mode = false`; `dsp-c/` v0.3.1 unchanged.

This is a central evidence index only. The controller implementation, C tests and engine event remain project-owned in Moog55; no shared runtime or cross-project implementation dependency is introduced.

## 10. Current cross-project status correction — 2026-12-28

See the detailed [cross-project status comparison](https://github.com/d5vnphr62h-lang/fm1-interop-specs/blob/b7ce32447bdcb324fa4f1fb04f3e31744612fc7b/docs/cross-project-status-comparison-2026-12-28.md) and the project-local reconciliation notes linked there.

### 10.1 Moog PR #163 / #165 exact-head correction

The earlier §9/§10 snapshots said the FM1Kit static package/recovery audit was queued. That is superseded by later exact-head workflow observations:
- PR #163 head 2cac52e8f04b13afb2f4336f97abd450e0bdc771: host run #52343193408 PASS; target workflow #52343193467 has target job PASS and FM1Kit audit job CANCELLED.
- PR #165 head cb5c1a568ba79fda11b37b8fd6b179dce8cd79ce: host run #52355139135 PASS; persistence run #52355139033 PASS; target workflow #52355139103 has target job PASS and FM1Kit audit job CANCELLED.
- PR #165 target package SHA-256: 223e28a1ebc15cb37036327fa65396328fe0a94b20721b1543f4d6be4a8ace69; package size 616,895 bytes.

Do not call the complete target workflow green. The target package build job passed on exact head, but the FM1Kit package/recovery audit did not complete. The standalone m55_952_ctrl helper is still not linked into the app firmware; app/MIDI adapter and opt-in config remain open.

### 10.2 Roland PR #20 / #37 current branch distinction

- PR #20 exact head 888fcec53568ab2e94120504d6da7ad2a83a93ad: workflow #51790273211 PASS; its description records 98/98 unit tests, 12/12 browser tests and 17/17 real-app scenarios. The branch is 98 commits behind current main and diverges from the newer firmware pipeline.
- PR #37 exact head a28756f7e9f9852da4381b793924f3b0f5850879: exact-revision host workflow #52354835612 PASS.
- Target-link run #304 / #52333889532 passed on source commit a5cd4a67a901b884a444a4987e9e725ccf9b7b80, not on current PR #37 head. Key sample-page, PCM and app source blobs differ, so #304 is not current PR #37 target-link proof.
- Current PR #37 app_audio() remains silent; page request/parser/queue probes do not prove live PCM playback.

Keep PR #20's tested browser CC120/CC123 and note-owner behavior as a feature source, but do not merge its entire old branch over current main. PR #37 is the main-based firmware/page-pipeline line; re-run target link on its exact current head.

### 10.3 FM Tune PR #24 / #54 and host adapter branches

- PR #24 head 414ece226c52731a5f8bc5f74d12f60cdc111af2: WebPlayer checks #52181314182 PASS; CodeQL #52181314159 PASS; WebPlayer CI #52181314158 PASS; isolated PI32v2 bring-up probe #52181314233 PASS. The probe excludes dsp-core and Fm1FirmwareRuntime; it is not a full FM Tune target image or hardware boot.
- PR #54 head 314686c12b51a46fef72e20b38cf05e47268963f: WebPlayer CI #51705654818 PASS; decimated YIN O2 benchmark #51705649103 PASS including ASan and UBSan; CodeQL #51705649093 PASS. No target firmware build or physical validation is established.
- PR #59 head 45c158a3a255ae3f051c3481dd7d2c229a02fff8: WebPlayer CI, checks and CodeQL all PASS on exact head.
- PR #60 head a2879aad6cbc72b938ddc2d66687dc881584a5ef: WebPlayer CI and CodeQL PASS on exact head; physical mobile output-route behavior remains unverified.

PR #24's firmware-first feature-parity plan currently calls the WebPlayer the functional reference implementation. This conflicts with the owner's later direction that the portable firmware core and versioned product contract are the source of truth and the WebPlayer is its emulator/conformance client. Preserve the feature-parity invariant, but resolve this authority wording before F1 inventory freeze.

### 10.4 Central validation hub status and register gap

- PR #19 remains Draft/open. Exact head e16425837dfbc7a150875ecb8de9de39cda2e93a; workflow #52355553336 PASS for the schema-and-vector-catalogue job.
- The machine-readable catalogue currently contains 31 entries. Its preflight is a classification report; it does not execute downstream product suites.
- test-vectors/evidence-register.json currently contains 15 records, including only two downstream Roland records from an older exact merge commit. It does not yet include the current exact-head Moog #165, Roland #37 page-pipeline or FM Tune #24/#54 evidence.
- PR #20's reusable firmware engineering research and the cross-project status comparison are documentation-only. They do not replace project CI or physical validation.

The register gap is explicit: central schema/vector CI passing must not be presented as downstream project conformance. The next central-hub update should add project-specific test IDs/evidence records for current runs, with exact commit, workflow, result and limitations; do not overload a generic test ID with a different project test.


### 10.5 Latest branch-head and source-selection correction

- PR #37 is now at head 2384775f6ec37b4d5777f2da1e0e2f432ff34567. Its latest host workflow #52360495383 passed on the immediately preceding head a14fb222cb941ee5de98b760661d51cfc033a448, but the workflow explicitly checks out source commit a5cd4a67a901b884a444a4987e9e725ccf9b7b80 for the queue/consumer/directory production sources. The PR-branch benchmark is compiled against that pinned source checkout. This does not test the current PR #37 production source files; current source blobs differ from a5cd. The 512-page benchmark is host-only and not PI32v2 timing.
- PR #37 current branch head 238477... has no workflow run after the latest documentation-only commit. Keep the historical #304 target link and #523604 host run attached to their exact source/branch identities.
- PR #19 current branch head is now b7eed81d864e17c9294c0d93e268b24d5c73a023 after this documentation-only status update. The schema/vector-catalogue workflow #52355553336 passed on the preceding code/test head e16425837dfbc7a150875ecb8de9de39cda2e93a; no new run is claimed for the documentation-only update.
- The central evidence register remains a separate update task. Do not convert a central docs update into downstream product CI evidence.



## Moog55 PR #165 — per-patch 952 mono retrigger and owner routing (2026-12-28)

**Exact head:** `388bb1459ca39ce25eb2c099101752692856f95c`  
**PR:** [#165 — Add bounded 952-inspired mono retrigger controller](https://github.com/d5vnphr62h-lang/moog55/pull/165), Draft.

- Host validation run #52360826031: PASS.
- User-patch persistence / fm1-base storage run #52360825870: PASS.
- PI32v2 target package run #52360825861: target build PASS.
- Schema-4 per-patch 952 settings round-trip; schema-3, schema-2 and schema-1 migration tests pass with OFF defaults.
- App-level 952 owner routing test passes: first gate, ANY_NEW_KEY retrigger, LOW priority, pitch-only handoff, final release and deferred patch-setting change.
- App-level panic ownership tests pass in both main-loop-first and audio-first orderings.
- Same-pitch transport owner isolation test passes: releasing one source token leaves the other source's held pitch gated.
- Canonical 911 and 952 C suites pass.

Package: 616,895 bytes; SHA-256 `b38f16b402378c721928c70fed70477e2ecc3842865111bea518a0cec6908ce9`. Image 183,136 B; RAM .data+.bss 40,924 / 98,304 B; RAM code 3,752 / 32,768 B; pool 227,780 / 344,064 B.

**Evidence boundary:** target build, not physical hardware validation or target WCET. Factory-patch generation explicitly preserves OFF / LOW / ANY_NEW_KEY defaults. FM1Kit static package/recovery audit remains queued. The 952 helper consumes accepted transitions from the existing M55 app owner table; this is project-specific and is not a shared runtime dependency. The 128-slot ring / 16-entry reserve is Moog-specific, not an Interspecs numeric requirement.


## 11. Exact-head project evidence register refresh — 2026-12-28

The machine-readable catalogue now contains 41 test definitions and the evidence register contains 26 records. Eight project-specific IDs were added so that the new evidence does not overload shared or unrelated test definitions.

### 11.1 Moog PR #165 — current exact head

- Exact head: `388bb1459ca39ce25eb2c099101752692856f95c`.
- Host validation #52361435895: PASS.
- User-patch persistence harness #52361435894: PASS.
- PI32v2 target package job #161954119808 in run #52361435959: PASS.
- FM1Kit static package/recovery audit job #161954636634 in the same run: PASS.
- Package size: 616,895 bytes; SHA-256: `b38f16b402378c721928c70fed70477e2ecc3842865111bea518a0cec6908ce9`.
- The current head includes app-level patch-local 952 routing, pitch-only handoff, schema-4 persistence and ownership/panic tests. This supersedes the earlier PR #165 status that said the app adapter was still absent and the FM1Kit audit was queued.
- Evidence remains host and target-toolchain evidence; no physical FM-1 validation, WCET measurement or flash is claimed.

### 11.2 Roland PR #37 — host and target evidence are pinned to older production source

- PR #37 head: `2384775f6ec37b4d5777f2da1e0e2f432ff34567`.
- Host workflow #52360864095 passed, but its log confirms a separate checkout of production source `a5cd4a67a901b884a444a4987e9e725ccf9b7b80` into `s760-source`.
- The exact-revision host result therefore applies to the pinned `a5cd4a6...` production source plus the PR #37 test harness; it is not a test of current PR #37 production source files.
- The PI32v2 target compile/link run #52333889532 also applies to `a5cd4a6...`, not current PR #37 HEAD.
- The next Roland gate remains a workflow revision that builds/tests the current PR #37 source tree itself, followed by a fresh PI32v2 link on that same source SHA. Live PCM playback remains a separate integration gate.

### 11.3 FM Tune / FM1UNE

- PR #24 head `414ece226c52731a5f8bc5f74d12f60cdc111af2`: WebPlayer CI #52181314158 PASS; isolated PI32v2 probe #52181314233 PASS. The probe excludes `dsp-core` and `Fm1FirmwareRuntime`; it is not a full product target image.
- PR #54 head `314686c12b51a46fef72e20b38cf05e47268963f`: WebPlayer CI #51705654818 PASS; decimated-YIN O2 benchmark #51705649103 PASS including sanitizer checks.
- No PR #54 target firmware build or physical validation is recorded. Option B remains the approved detector baseline; the PR #54 decimated-YIN path remains a separate candidate.

### 11.4 Interspecs central workflow

- PR #19 exact head before this register update: `2fab1cdb54518b8ee71359731f7f0a25bada25b0`.
- Validate Specification Vectors run #52361690725 passed on that head. This validates the pre-update catalogue/schema/vector state only.
- The catalogue and evidence-register files have now been updated on this branch. A fresh workflow run is required before the updated central files can be marked CI-proven.

The register records source commit SHA, workflow, run URL, environment and limitations. For the Roland pinned-source workflow, `commit_sha` is the production source actually checked out; the PR trigger head and its limitation are stated explicitly. No merge, product-code change, firmware flash or hardware action was performed.


## 11.5 Roland source-tree availability correction

A direct directory comparison confirms that the current PR #37 source tree does not contain the production modules that the host workflow compiles from pinned commit `a5cd4a67a901b884a444a4987e9e725ccf9b7b80`:

- `firmware/common/s760_page_request_queue.c`
- `firmware/common/s760_sample_page_request_consumer.c`
- `firmware/common/s760_sample_page_cache.c`
- `firmware/common/s760_sample_directory.c`

The current PR #37 `firmware/common` tree contains a changed `s760_sample_page.c/.h`, but not those four modules. Therefore the next Roland gate is **not** simply to change the workflow's checkout ref. It requires a reviewed, selective source integration of the missing queue/consumer/cache/directory modules into the current main-based branch, reconciliation against the changed page API and current PCM/app code, and only then exact-head host and PI32v2 target validation.

Do not copy the old modules blindly or label the existing pinned-source pass as current PR #37 production evidence. The source/API integration is a separate engineering change; no such source change was made in this audit.


## 11.6 Roland page-pipeline integration contract mismatch

The old pinned page-pipeline modules also do not match current PR #37's page/audio contracts:

- Old page API is descriptor-based (`s760_sample_desc_t` / `s760_sample_page_t`); current `s760_sample_page.h` parses S7PG v1 payloads into `s760_pcm_sample_t`.
- Old page cache payload capacity is 1,024 bytes; current S7PG parser accepts payloads up to 16,372 bytes (44-byte header plus PCM16 data). Cache capacity and page granularity therefore need an explicit bounded design and RAM budget.
- Old app source included PCM engine/queue, sample-bank and load-request objects. Current PR #37 app has removed these integrations and keeps `app_audio()` deliberately silent.
- Current PCM sample objects alias the page payload buffer. The future integration must define cache pin/unpin and generation ownership across active voices and release tails before a cache slot can be reused.

The Roland next gate is now defined as an adapter/contract reconciliation across S7DR directory metadata, S7PG payload parsing, cache residency and PCM voice lifetime—not a simple workflow ref change or blind source copy. Keep the current silent-app and no-hardware-playback status explicit.


## 11.7 Roland S-760 paged-audio integration design proposal

A reviewable project design is now available at [S-760 page pipeline integration design](https://github.com/d5vnphr62h-lang/rs760-for-fm1/blob/docs/s760-page-request-pipeline-contract-2026-12-28/docs/architecture/s760-page-pipeline-integration-design-2026-12-28.md), commit `d3a307476f92b13c3c6f901105980d998735a4cd`.

The design recommends retaining S7DR v1 raw PCM16 pages (maximum 512 frames / 1,024 PCM bytes) as the streaming page contract and keeping the current S7PG v1 self-describing payload parser separate unless an owner-approved new format version is chosen. It explicitly identifies the remaining contiguous-sample versus paged-cache mismatch and proposes a separate paged PCM resolver/voice ownership layer.

Six project-specific acceptance definitions were added to the central catalogue: `S760-FORMAT-001`, `S760-PAGE-QUEUE-001`, `S760-PAGE-CACHE-001`, `S760-PAGE-IO-001`, `S760-PAGED-PCM-001` and `S760-PAGE-TARGET-001`. All are `PROPOSED`; no evidence records were created and none is marked as implemented or passed.

The proposed implementation gates are: canonical format decision; directory/parser reconciliation; queue/cache/consumer host tests; paged PCM resolver and voice pin lifetime; exact-SHA PI32v2 link/RAM/WCET; then separately authorized hardware validation. No product code or workflow was changed.


## MIDI router resynchronization follow-up — 2027-01-02

FM1UNE Draft PR #77 (head `d6187db9481a4584629780b17a5e237f03459dbb`) adds a portable C disconnect operation that resets partial parser state, clears ownership for one logical source and queues a source-wide runtime `ALL_NOTES_OFF`. Its native tests also connect queue overflow to a global panic/resynchronization path. These behaviours are generalized into central synthetic ROUTE-004 vectors; the FM1UNE implementation remains product-local.

The candidate C router identifies USB/BLE/LOCAL source classes rather than distinct physical endpoint IDs and declares a serialized single-owner/single-thread contract. Those are not universal shared numeric or concurrency requirements. Projects must state their endpoint granularity and producer/consumer topology explicitly.

FM1UNE PR #77 exact-head workflow observation: WebPlayer CI, WebPlayer checks/native C tests, CodeQL and isolated PI32v2 probe passed. Native iOS Host run `53229692807` concluded failure because the Swift-core-test job was cancelled; the iOS Simulator build job succeeded. No Swift test assertion failure was observed in the available job metadata. Treat native host tests as INCONCLUSIVE pending a clean rerun; no physical iPhone/FM-1 test is claimed.

FM1UNE PR #78's source-derived parameter registry and CC-source consistency method are already documented in `docs/fm1une-parameter-registry-source-review.md`. Exact-head registry tests passed in both WebPlayer CI workflows. The registry remains unapproved and FM1UNE-specific; no CC numbers or meanings are transferred to M55.
