# Existing project test inventory

**Status: Initial repository-source inventory — not a claim that every listed test has just been executed.**
**Inventory date:** 2026-12-27.
**Repositories inspected:** `fm1-interop-specs`, `fm1une`, `moog55`, `rs760-for-fm1`.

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
- `docs/MIDI_PROTOCOL.md` documents a provisional CC map and browser prototype behavior.
- `docs/FEATURE_PARITY.md` distinguishes shared C/WASM/firmware-adapter DSP from web-only and unverified hardware behavior.

### Mapping/compatibility caveats
- The documented CC mapping is project proposal v0, not stock FM-1 firmware behavior.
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
- MIDI queue tests are project-local. Shared MIDI transport evidence does not establish queue correctness or sampler voice behavior.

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
