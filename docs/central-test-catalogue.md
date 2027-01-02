# Central cross-project test catalogue

**Status: Proposed test design — catalogue entries are not executed results.**
**Catalogue revision:** 0.1.0-draft.

This is the first normalized catalogue derived from the source inventory. IDs are provisional and must remain stable once approved. Existing project tests keep their original names; central IDs link to them rather than renaming or moving product tests.

**Machine-readable boundary:** only entries present in `test-vectors/central-test-catalogue.json` are current normalized catalogue records. Additional sub-IDs and rows in the planning matrices below (for example USB-002, BLE-002, ROUTE-003, M55-ENG-002 and HW-USB-002) are candidate decomposition/work items only; they are not yet machine-readable entries, executed tests or evidence records.

## 1. Required catalogue fields

Every test entry should eventually be machine-readable with these fields:

| Field | Meaning |
|---|---|
| `id` | Stable central identifier |
| `title` | Short test name |
| `class` | Primary test class |
| `layer` | L0–L5 validation layer |
| `equipment` | NONE / HOST / FM1 / FM1+HOST / TARGET_TOOLCHAIN |
| `scope` | Generic or project-specific |
| `runner_project` | Repository that actually owns/runs the command; distinct from the projects that may consume the result |
| `source_paths` | Repository-qualified references in `repository:path` form; never assume a path belongs to the runner when the source is a central review document |
| `direction` | Device→host / host→device / bidirectional / N/A |
| `prerequisites` | Required software, device, firmware, ports and permissions |
| `procedure` | Reproducible actions or automated command |
| `expected` | Observable pass criteria |
| `evidence` | Logs, traces, vector IDs, CI run or measurement |
| `consumers` | Project requirements that may use this result |
| `limitations` | Explicit non-claims |

## 2. Proposed no-FM-1 campaign

| ID | Test | Class / layer | Equipment | Expected result and evidence | Candidate consumers |
|---|---|---|---|---|---|
| PRO-001 | SysEx v0.3 frame/schema validation | PROTOCOL / L0–L1 | NONE | Schema and scenario replay pass on exact commit | Interspecs; future consumers only if adopting v0.3 |
| PRO-002 | SysEx stream and real-time interleave | PROTOCOL / L1 | NONE | Stream vectors decode and malformed streams reject | Interspecs; project adapters need own tests |
| MIDI-001 | Logical MIDI 1.0 message semantics | PROTOCOL / L1 | NONE | Note, CC, PC, Pitch Bend, real-time and Running Status fixtures pass | All projects with MIDI |
| USB-001 | USB-MIDI Event Packet encode/decode | TRANSPORT / L1 | NONE | Supported CIN/channel/cable bytes match golden vectors; unsupported profile cases reject | All projects with USB-MIDI |
| USB-002 | USB-MIDI SysEx packetization/reassembly | TRANSPORT / L1 | NONE | F0…F7 sequences round-trip; per-cable state isolated | Projects using USB SysEx |
| BLE-001 | BLE-MIDI packet timestamp encoding/decoding | TRANSPORT / L1 | NONE | Header, timestampLow rollover, Running Status and event order pass | All projects with BLE-MIDI |
| BLE-002 | BLE-MIDI ATT payload boundary | TRANSPORT / L1 | NONE | MTU 23..517 and min(512, MTU−3) enforced | All BLE-MIDI adapters |
| BLE-003 | BLE-MIDI SysEx fragmentation/reassembly | TRANSPORT / L1 | NONE | Single and multi-packet SysEx round-trip; only SysEx fragments | Projects using BLE SysEx |
| BLE-004 | BLE-MIDI malformed/truncated packet rejection | TRANSPORT / L1 | NONE | Invalid header, timestamp, payload and incomplete SysEx reject cleanly | All BLE-MIDI adapters |
| MAP-001 | Mapping-table structural validation | MAPPING / L0–L1 | NONE | CC/note/channel/range uniqueness and declared implementation status validated | FM1UNE, Moog, Roland (separate mapping profiles) |
| MAP-002 | Mapping simulator: input event → expected control | MAPPING / L1 | NONE | Each project's mapping vectors produce exact target action without echo | Project-specific adapters |
| ROUTE-001 | Note ownership and Note Off pairing model | ROUTING / L1–L2 | NONE | Note Off returns to captured route/channel after config changes | FM1UNE/Moog/Roland adapters where applicable |
| ROUTE-002 | Echo/duplicate prevention | ROUTING / L1–L2 | NONE | Intentional Thru distinguished from accidental loop; duplicate count zero | All MIDI projects |
| ROUTE-003 | Port state and disconnect state machine | ROUTING / L1–L2 | NONE | disconnect clears stale ownership; reconnect doesn't silently switch endpoint | All MIDI projects |
| ROUTE-004 | Source-scoped disconnect and queue-overflow resynchronization | ROUTING / L1–L2 | NONE | source parser/notes are cleared without releasing other sources; overflow recovery converges router and runtime ownership | All MIDI projects |
| HOST-001 | Browser API capability probe | PLATFORM / L0–L3 | HOST optional | API presence/permission/runtime reported, not inferred from browser label | FM1UNE, Moog, webplayer |
| HOST-002 | Native MIDI API capability matrix | PLATFORM / L0–L3 | NONE for documentation; HOST for execution | CoreMIDI/Android MIDI/Windows/macOS claims tied to version/source | All projects |
| HOST-003 | Virtual MIDI loopback | PLATFORM / L3 | HOST | Host can send/receive exact event sequence through named virtual ports | Host adapters; not FM-1 evidence |
| HOST-004 | DAW input/output routing | PLATFORM / L3 | HOST | Named DAW/app route passes each direction independently | Exact app integration only |
| HOST-005 | Native MIDI host bridge permission, endpoint and teardown lifecycle | PLATFORM / L1–L3 | HOST | permission, enumeration, selection, hot-plug, send failure and teardown are independently observable | Native-host projects |

### Current baseline links

- PRO-001/002 and MIDI/USB/BLE fixtures: Interspecs PR #18 files `scripts/validate_v03_vectors.py`, `scripts/validate_midi_vectors.py`, `scripts/validate_midi_transport_vectors.py`, `scripts/validate_midi_transport_encoder_vectors.py` and their test-vector catalogues.
- ROUTE-001/002/003/004: project implementations and tests exist in FM1UNE and Moog; Interspecs defines shared synthetic contracts, not production router conformance. ROUTE-004 is generalized from FM1UNE PR #77 with source-scoped disconnect and global overflow-recovery cases.
- HOST-001/002/003/004/005: documented capability and proposed procedures; physical/host execution is not established by the current fixture CI. HOST-005 is a proposed native-bridge lifecycle procedure, not an iOS implementation.

## 3. Project-local tests to index, not centralize

| ID | Project | Existing suite / area | Equipment | Reason it remains local |
|---|---|---|---|---|
| FM1UNE-DSP-001 | FM1UNE | Native C DSP unit tests | NONE | Canonical DSP implementation is project-owned |
| FM1UNE-DSP-002 | FM1UNE | Native C ↔ WASM parity | NONE | Exact FM1UNE DSP semantics |
| FM1UNE-DSP-003 | FM1UNE | Firmware runtime adapter tests | NONE / target-specific later | Adapter behavior is project-specific |
| FM1UNE-WEB-001 | FM1UNE | F0 detector, monitor safety and record-bus tests | NONE | AudioWorklet/WebPlayer behavior |
| FM1UNE-WEB-002 | FM1UNE | Feature parity and diagnostic console | NONE | Web UI/diagnostic contract |
| M55-ENG-001 | Moog 55 | C/JS engine and numerical parity | NONE | M55 synthesis engine |
| M55-ENG-002 | Moog 55 | Filter stability, voice stealing, SPSC | NONE | Engine internals |
| M55-SEQ-001 | Moog 55 | Sequencer/arpeggiator transport tests | NONE | M55 musical behavior |
| M55-PATCH-001 | Moog 55 | Patch library validation and cable behavior | NONE | Patch graph semantics |
| M55-UI-001 | Moog 55 | Headless Chromium UI smoke | HOST | M55 UI behavior |
| M55-FM1-001 | Moog 55 | FM1LINK profile, integration and autoselect tests | NONE | Profile-specific port and message decoding |
| S760-PCM-001 | Roland S-760 | PCM engine tests and sample-page tests | NONE | Sampler PCM implementation |
| S760-KEY-001 | Roland S-760 | Key-state and MIDI audio-command queue | NONE | Project queue and voice semantics |
| S760-FMT-001 | Roland S-760 | Sample format and packer tests | NONE | Roland sample storage format |
| S760-PERF-001 | Roland S-760 | Deterministic PCM benchmark | HOST | Target-specific performance baseline |
| S760-TARGET-001 | Roland S-760 | PI32v2 compile/link smoke | TARGET_TOOLCHAIN | Target compiler and ABI constraints |
| S760-UI-001 | Roland S-760 | Responsive browser layout smoke | HOST | Project UI behavior |

## 4. FM-1-required campaign

| ID | Test | Class / layer | Equipment | Pass criteria |
|---|---|---|---|---|
| HW-USB-001 | FM-1 USB enumeration and stable port identity | HARDWARE / L4 | FM1+HOST | Correct named MIDI endpoint appears and can be opened/closed |
| HW-USB-002 | Physical Note On/Off FM-1→host | HARDWARE / L4 | FM1+HOST | 100 cycles; no loss, duplicate or stuck note |
| HW-USB-003 | Physical host→FM-1 Note On/Off | HARDWARE / L4 | FM1+HOST | 100 cycles; exact expected response |
| HW-USB-004 | USB CC/Pitch Bend/Program Change/real-time | HARDWARE / L4 | FM1+HOST | Supported message classes preserved; unsupported recorded explicitly |
| HW-BLE-001 | BLE pairing and MIDI service discovery | HARDWARE / L4 | FM1+HOST | Correct BLE-MIDI service/characteristic and GATT properties confirmed |
| HW-BLE-002 | BLE notification subscription and initial read | HARDWARE / L4 | FM1+HOST | Initial read empty; notification path active |
| HW-BLE-003 | BLE-MIDI device→host | HARDWARE / L4 | FM1+HOST | 100 cycles; no loss/duplicate/stuck notes |
| HW-BLE-004 | BLE-MIDI host→device | HARDWARE / L4 | FM1+HOST | 100 cycles; exact expected response |
| HW-BLE-005 | BLE-MIDI MTU/packet size and SysEx | HARDWARE / L4 | FM1+HOST | Observed negotiated MTU and valid characteristic value sizes |
| HW-LIFE-001 | USB/BLE disconnect/reconnect | HARDWARE / L4 | FM1+HOST | 10 cycles; no stale notes, stale SysEx or silent route switch |
| HW-MAP-001 | Capture physical key/button/encoder/master messages | MAPPING / L4 | FM1+HOST | Raw traces and exact firmware profile recorded before mapping claims |
| HW-ROUTE-001 | Simultaneous input/output and echo test | ROUTING / L4 | FM1+HOST | No unintended duplicate/feedback loop |
| E2E-001 | FM-1 ↔ host ↔ selected project webplayer/DAW | INTEGRATION / L5 | FM1+HOST | Exact app, version, direction and feature path pass |
| E2E-002 | Project-specific mapping and control feedback | INTEGRATION / L5 | FM1+HOST | Only the named project mapping and firmware profile pass |

Use `docs/host-validation-run-sheet.md` as the current physical procedure. These IDs are proposed normalization labels, not completed tests.

## 5. Mapping design: shared method, separate profiles

A generic mapping test harness should accept a profile document with:

- profile ID and revision;
- firmware family and exact known firmware scope;
- source event (status, channel, data bytes, transport);
- destination action/parameter;
- value transform, range, dead zone and relative/absolute interpretation;
- note ownership and release behavior;
- echo policy and feedback policy;
- implementation status: IMPLEMENTED / PROPOSED / UNSUPPORTED / UNKNOWN;
- evidence references.

Do not combine these maps into one universal FM-1 map. At minimum maintain separate profiles for:
1. stock FM-1 V16 (only observed/documented behavior);
2. FM1 Open V14 (separate source-backed firmware);
3. RemoteFM1 custom firmware;
4. FM1UNE project CC map;
5. Moog M55 stock-MIDI and RemoteFM1 decoder profiles;
6. Roland S-760 project MIDI mapping when specified.

A mapping simulator can run without FM-1 using synthetic event vectors. A physical capture test is still required to prove what a particular firmware actually emits.

## 6. Priority and sequencing

### Priority P0 — central foundations
- stable ID and evidence schemas;
- protocol and transport test index;
- host-vs-hardware separation;
- mapping profile schema and simulator contract;
- traceability to exact project commits.

### Priority P1 — useful first campaign
- no-device transport/protocol vectors;
- mapping static checks and synthetic replay;
- project CI links and no-hardware preflight report;
- host-only virtual MIDI and API probes.

### Priority P2 — hardware campaign
- USB/BLE device tests and exact firmware capture;
- project mapping tests against observed device traces;
- app/DAW end-to-end combinations.

### Priority P3 — automation
- machine-generated project impact report;
- CI status aggregation;
- scheduled revalidation when OS/browser/DAW versions change.

## 7. Explicit non-goals

The catalogue does not merge or replace project test suites, create a universal mapping, infer physical behavior from simulation, claim that every DAW supports bidirectional MIDI, or imply firmware is flashable. A central test ID is a traceability handle, not a certification label.


## 8. Exact project-suite catalogue entries

The machine-readable catalogue now includes these project-local suites, mapped to exact source paths and CI commands observed on each repository's current `main` branch:

| Central ID | Project | Exact command / workflow | Layer | Equipment |
|---|---|---|---|---|
| FM1UNE-DSP-001 | FM1UNE | `make clean test wasm` via `.github/workflows/ci.yml` | L1–L2 | NONE |
| FM1UNE-WEB-001 | FM1UNE | Node test files for F0/monitor, feature parity and diagnostics | L1–L2 | NONE |
| M55-ENG-001 | Moog 55 | `sh tests/run_all.sh` via `.github/workflows/ci.yml` | L1–L2 | NONE |
| M55-FM1-001 | Moog 55 | FM1LINK profile, integration and autoselect tests within `tests/run_all.sh` | L1–L2 | NONE |
| S760-PCM-001 | Roland S-760 | `sh tests/run_s760_pcm_tests.sh` | L1–L2 | NONE |
| S760-FMT-001 | Roland S-760 | `python3 tests/test_s760_sample_pack.py`, also called by the PCM runner | L1–L2 | NONE |
| S760-PERF-001 | Roland S-760 | `sh tests/run_pcm_benchmark.sh` | L2 | NONE |
| S760-TARGET-001 | Roland S-760 | `s760-pi32v2-compile-smoke.yml` | L2 | TARGET_TOOLCHAIN |

These entries are not new test implementations. They are stable cross-project references to existing project suites. Their result must still be taken from the project's own workflow on the exact commit.

The central preflight classifier has separate groups for:
- no-device central CI-ready tests;
- host-required tests;
- FM-1 hardware-required tests;
- target-toolchain-required tests;
- project mapping/catalogue follow-up.

This prevents a PI32v2 compile check from being confused with a physical FM-1 test, and prevents host-only tests from being reported as hardware passes.


## 9. Firmware control and display parity methods

Two additional machine-readable entries are now present as **PROPOSED** methods (not executed tests or evidence):

| ID | Proposed test method | Scope | Equipment | Boundary |
|---|---|---|---|---|
| CONTROL-001 | Project-specific encoder/external MIDI CC → named parameter → DSP/state/UI feedback | Project-specific | NONE | Each project retains its own channel, CC, relative/absolute and value-scaling contract. No universal CC map is implied. |
| UI-002 | FM-1 full-screen layout and firmware feature discoverability parity | Project-specific | HOST | Host geometry and screen-model tests do not prove physical TFT rendering or control behavior. |

The Moog source audit demonstrates why these need separate assertions: an engine module may compile and pass DSP tests while its control route is gated, its MIDI CC map differs from the WebPlayer's Learn behavior, or its firmware screen exposes only a subset of the WebPlayer feature model.

FM Tune Draft PR #24 already defines a feature-access rule: every WebPlayer-visible feature needs a named firmware route or explicit unavailable status. Roland Draft PR #29 already contains a fixed 1200×675 chassis and rotate/scale layout work. The central IDs index test methods only; those product-specific implementations and tests remain locally owned.


## 10. Project-specific acceptance matrix

The proposed methods are expanded into a project-owned acceptance contract in [project-control-display-acceptance-matrix.md](project-control-display-acceptance-matrix.md). It defines separate discovery, control, state, runtime, feedback and output evidence edges; separate Moog, FM Tune and Roland acceptance rows; and a result-recording template.

The Moog section records the owner's 2026-12-27 report against package SHA-256 `a9fad1149838d81b1d14a9e0f40fc93690bd1685371899603f11ad0e60ebb5d9`: feature pages are visible, but physical encoder parameter changes and expected audible changes are not working as in the WebPlayer. This is a reported physical failure to investigate, not a central CI pass. The earlier 20-Dec package hash is a different historical artifact and is not substituted for this identity.

FM Tune retains its own channel-1/learned-profile mapping and existing PR #24 feature-access rule. Roland retains its own S-760 object/control model. No shared CC map or common runtime is introduced.
