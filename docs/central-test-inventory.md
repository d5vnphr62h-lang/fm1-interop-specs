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
