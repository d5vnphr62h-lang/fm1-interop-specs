# WebPlayer-first firmware architecture and cross-project foundation study

**Date:** 2026-12-27  
**Status:** Architecture research / proposal; not an implementation mandate.  
**Scope:** Moog Modeler 55, FM Tune (FM1UNE), Roland S-760 × FM-1, and the central FM-1 interoperability/validation work.  
**Governance:** Documentation-only study. No product implementation, firmware, licence, deployment, merge or flash changes are authorized by this document.

## 1. Executive conclusion

A WebPlayer-first development route is viable and should become the preferred development model for new FM-1 instrument features, provided that "WebPlayer-first" means **one portable instrument implementation with multiple host adapters**, not copying the browser application wholesale into the MCU.

The target architecture is:

- The WebPlayer is the first complete, fast-iteration reference host.
- A portable instrument core owns musical behavior, parameter semantics, state transitions and (where appropriate) DSP.
- The same core is compiled to WebAssembly for the browser and native target code for the FM-1.
- Browser and hardware adapters provide audio I/O, MIDI, physical controls, display, storage and lifecycle services.
- The WebPlayer remains a functional test/diagnostic surface, not a separate emulator with its own independent behavior.

This is a reversal of the original firmware-first/emulator framing. It does **not** mean the HTML/CSS/DOM interface or browser APIs can execute directly on the FM-1 MCU. The visual design and semantic UI model can be shared; the renderer and hardware I/O remain host-specific.

The strongest existing proof of this approach is FM Tune's approved shared-DSP design and its current C11 → WebAssembly/native-C pipeline. Moog has a partial C/JS/firmware sharing pattern, but not a single shared executable core for all WebPlayer DSP and firmware behavior. Roland currently has a native C firmware slice and separate UI model; it is the least migrated to a WebPlayer-first shared-core structure.

## 2. What the current repositories actually share

Repository inventory at 2026-12-27:

| Repository | Main implementation character | Browser/firmware relationship | Current maturity |
|---|---|---|---|
| `moog55` | JavaScript WebPlayer + canonical C11 M55 engine + fm1-base firmware app | C engine synchronized into firmware; WebPlayer AudioWorklet still has matching JS implementations/helpers in parts of the DSP path | Partial shared core; UI/control contract diverges |
| `fm1une` | C11 `dsp-core`, WASM browser adapter, native portable firmware runtime | Same C functions compile to WASM and native C; WebPlayer calls WASM, firmware runtime calls C | Most complete shared-core pattern; actual vendor FM-1 firmware target remains unverified |
| `rs760-for-fm1` | Native C firmware app, common PCM/key-state modules, host tests | Firmware-side C only at present; no corresponding WebPlayer/WASM engine proven in the inspected tree | Firmware/host-first slice; sampler DSP and UI remain incomplete |
| `fm1-interop-specs` | Protocol, test catalogue, validation architecture | Cross-project message/test contracts; not a shared runtime or HAL | Documentation/contract layer |

There is no separate, implemented, shared FM-1 Foundation/HAL repository among the four accessible project repositories at this time. The previously discussed "FM1 Pocket Foundation" is an architectural proposal, not evidence that a common platform codebase already exists.

## 3. The viable WebPlayer-first architecture

### 3.1 Layer boundaries

| Layer | Canonical ownership | WebPlayer host | FM-1 host |
|---|---|---|---|
| Instrument model | Project-specific core | Calls core API | Calls same core API |
| Parameter schema | Project-specific stable IDs, units, ranges, defaults, transforms | Binds UI controls | Binds physical controls and display |
| State machine | Project-specific mode/page/object transitions | Browser navigation and visual state | Buttons/encoders and firmware page state |
| DSP/audio engine | Project-specific portable C where suitable | WASM in AudioWorklet; browser-only stages explicitly labelled | Native C in bounded audio callback |
| Control router | Common semantics, project-specific mappings | DOM, keyboard and MIDI events | physical encoders/buttons/keys, USB/BLE MIDI |
| Audio I/O | Host adapter | Web Audio capture/output/monitor | codec/ADC/DAC/DMA or platform audio service |
| MIDI transport | Shared normalized event contract | Web MIDI/BLE bridge where supported | USB/BLE/TRS implementation as available |
| UI specification | Semantic pages, control assignments, labels, value feedback | HTML/CSS responsive chassis | 240×240 TFT renderer and LEDs |
| Persistence | Project-specific schemas over common storage contract | browser file/local storage | internal slots/platform settings API |
| Diagnostics | Common event/result vocabulary | browser diagnostics | firmware counters/telemetry |

### 3.2 Source-of-truth rule

For each feature, designate exactly one owner:

- Algorithm/musical behavior: portable project core.
- Parameter identity and transform: project parameter schema.
- Control mapping: project control profile plus normalized event contract.
- Display labels/layout: semantic UI/page definition; target renderer is separate.
- Transport/device operations: host adapter.
- Tests: shared test vectors wherever behavior is deterministic, plus target-specific hardware tests.

A WebPlayer control must not have a private behavior that firmware silently lacks. A firmware control must not mutate private state that the WebPlayer cannot inspect or reproduce unless explicitly marked hardware-specific.

### 3.3 UI: what can and cannot be shared

The browser's HTML/CSS, DOM, WebAudio and browser APIs are not a practical direct MCU runtime. WebAssembly does not expose the DOM directly; browser APIs remain host imports/glue. AudioWorklet is a browser-specific real-time host. See the references in section 8.

What *can* be shared:

- Page and mode identifiers.
- Parameter IDs, labels, units, ranges, value formatting and edit increments.
- Which physical controls are assigned to which visible parameters.
- Navigation/state transition definitions.
- Availability flags (implemented, host-only, hardware-pending, unavailable).
- UI snapshots: selected page, selected object, focused parameter, values and status.
- Layout constraints and component geometry as declarative design tokens.

Then use two renderers:
1. Full WebPlayer chassis renderer (1200×675 virtual surface and browser-responsive layout).
2. FM-1 TFT renderer (240×240) that presents the same semantic page/state using compact layout.

This is how to obtain feature/behavior parity without forcing the MCU to render a browser page.

## 4. Cross-project common foundations

These are candidates for a future shared FM-1 platform contract/library. They should be designed once, then adopted project by project; they are not yet proven common source code.

### FND-01 — Hardware/platform adapter contract

Common contract for clock/timer, input event polling, encoder deltas, button/key edges, audio buffers, MIDI send/receive, display primitives, internal settings storage, watchdog and reset/recovery hooks.

Important distinction: M55's current candidate pins `fm1-base`; Roland's inspected integration targets a Dinghy/Felucca-family platform contract. These are related FM-1 platform lineage references, but this audit has **not** proved that the exact source revisions expose an identical ABI or are interchangeable. Build a compatibility adapter, not an assumption.

### FND-02 — Normalized control event model

Canonical event types should include:
- key Note On/Off with source ownership;
- button press/release/long-press where supported;
- encoder signed relative detents and optional absolute values;
- normalized parameter set/increment/decrement;
- MIDI CC/NRPN/SysEx decoded events;
- page/mode/object focus changes.

Every event carries source, transport, channel/device identity, timestamp/tick where available, and ownership/echo metadata. Project-specific profiles resolve events to project parameter IDs. No universal CC number map is imposed.

### FND-03 — Parameter and UI registry

A shared schema shape, not shared parameter names:
- stable project-scoped parameter ID;
- owning object/page;
- type, min/max/default, unit and display formatter;
- relative encoder step and absolute normalized transform;
- read/write/automation capability;
- DSP/runtime destination;
- availability status per host;
- control assignment policy.

This directly addresses the M55 finding: a page can exist and a value can be displayed while the physical control route or runtime handoff is absent.

### FND-04 — Real-time audio contract

Common bounded callback rules:
- no heap allocation, file/network/UI work, logging or unbounded loops;
- explicit sample rate, frame count, channel layout and numeric format;
- fixed/preallocated memory ownership;
- bounded SPSC event queue or double-buffered parameter snapshots;
- telemetry snapshots separated from audio-thread state;
- explicit reset, bypass, panic and note-release semantics;
- worst-case execution-time and RAM budgets measured on the exact target.

DSP itself remains project-specific unless the algorithms genuinely overlap and the owner approves extraction.

### FND-05 — MIDI transport and routing contract

Reuse transport-independent decoding, normalized event representation, source ownership, echo prevention, reconnect behavior, SysEx framing and test harnesses. Keep project-specific mappings separate:
- M55 custom channel 15 panel output and channel 16 parameter input remain M55-specific.
- FM Tune retains its own channel-1 protocol/learned profiles.
- Roland uses its own multitimbral sampler channels and object/controller semantics.

The central SysEx proposal is a transport protocol contract, not a replacement for each instrument's musical MIDI map.

### FND-06 — Persistence contract

A common interface for bounded read/write/commit, schema version, integrity check, interrupted-write behavior, capacity query and error reporting. Actual storage format and allocation remain project-owned. No SD assumptions: FM-1's internal-slot constraint remains binding.

### FND-07 — Diagnostics and acceptance

Common event counters and test result vocabulary: PASS / FAIL / BLOCKED / INCONCLUSIVE / NOT-RUN. Common evidence identity fields: source commit, binary/package hash, target revision, profile, sample rate/block size, test fixture and raw observations.

Central catalogue methods CONTROL-001 and UI-002 should be reusable; actual mappings and test vectors remain project-specific.

## 5. Project-by-project migration assessment

### 5.1 FM Tune — reference architecture to build on

FM Tune already has the strongest implementation of the proposed pattern:
- portable C11 `dsp-core/`;
- WebAssembly build consumed by the AudioWorklet;
- native C firmware runtime adapter;
- deterministic native/WASM comparisons;
- feature parity matrix that marks web-only stages honestly.

This is the reference design for new shared DSP work. It is not yet a complete FM-1 firmware product: the firmware README explicitly says no verified vendor target/HAL/flashable image exists, and the physical hardware F0 fact sheet remains a gate.

Recommended direction: preserve this structure and extend it to parameter registry/control model/UI state, not just DSP.

### 5.2 Moog Modeler 55 — migrate from duplicated behavior toward shared core

M55 already has a canonical C11 `engine-c/` and a build-time `firmware/sync_engine.py` staging process. The C engine is used by native firmware; the WebPlayer AudioWorklet contains matching JS DSP functions/helpers and tests in several areas. Some extracted modules (902, 984, 911, 904A, 921) have parity-oriented test coverage, but the README itself limits the claim: this is not yet a complete patchable module graph, and some 911 routing is not yet the production path.

Recommended direction:
1. Make C the sole canonical implementation for each DSP primitive that must match across targets.
2. Compile those exact C sources to WASM and call them from the WebPlayer AudioWorklet.
3. Keep browser-only capture/visualization/asset handling in JS.
4. Define one M55 parameter/page registry consumed by WebPlayer and firmware control/render adapters.
5. Define one encoder-to-parameter dispatch path, with EDIT/mode availability exposed as state rather than a silent drain.
6. Replace source-copy synchronization with a deterministic shared-source build/include strategy or a generated, hash-verified staging step that fails if the firmware copy differs from canonical C.

Do not rewrite the entire M55 WebPlayer at once. Migrate one module/parameter path at a time and prove JS/WASM/native parity before removing the legacy JS implementation.

### 5.3 Roland S-760 × FM-1 — establish the WebPlayer model before expanding firmware

Roland currently has a native C app/UI/control slice and a separate C PCM engine. The inspected app says audio is intentionally silent in the current bring-up slice; sample voice engine/storage and the full S-760 object editor remain incomplete. It targets a Dinghy/Felucca-family base, with target build/hardware verification gates.

Recommended direction:
1. Write the full S-760 semantic state model and control/page registry first.
2. Build the WebPlayer editor around the same Volume → Performance → Patch → Partial → Sample model and the same parameter IDs/state transitions.
3. Keep the sample renderer portable C from the start; compile to WASM for WebPlayer preview/tests and native C for FM-1.
4. Keep external sample library/host streaming as an explicit host service, with bounded FM-1 cache windows; do not pretend browser file access is firmware storage.
5. Keep UI renderers separate but driven from the same semantic snapshot.

The Roland project must remain an S-760 sampler, not be simplified into a generic WAV player.

### 5.4 Central interop project — grow into contract/validation hub, not monolithic engine

Keep `fm1-interop-specs` as:
- shared platform/API contracts;
- normalized event and parameter schema definitions;
- SysEx transport contract;
- cross-project test catalogue and acceptance matrices;
- evidence register and validation tooling.

Do not place M55, FM Tune or Roland DSP engines in this repository. Do not force one product's parameter model onto another.

## 6. Proposed shared foundation structure (future, not yet created)

A future `fm1-platform-contracts` or `fm1-pocket-foundation` repository could contain:

- `include/fm1_platform_api.h` — abstract HAL contract;
- `include/fm1_event.h` — normalized input/control events;
- `include/fm1_parameter_schema.h` — stable parameter descriptor types;
- `include/fm1_audio_contract.h` — audio block and real-time rules;
- `include/fm1_midi_transport.h` — transport-independent MIDI event/ownership API;
- `include/fm1_storage.h` — bounded storage interface;
- `schemas/` — JSON schemas for parameter registries, page maps, device profiles and evidence;
- `tests/vectors/` — control, MIDI, state transition and audio boundary vectors;
- `adapters/web/` — browser audio/MIDI/UI host contracts;
- `adapters/fm1-base/` and `adapters/dinghy/` — platform-specific adapters only after ABI comparison and owner approval.

This repository must not absorb project-specific DSP, patch/sample formats, preset banks, proprietary UI assets or project control maps. First prove that two projects can consume one contract without semantic compromise; only then extract code.

## 7. Migration gates and acceptance

### Gate A — inventory/contract

For each project, enumerate every visible WebPlayer feature, every page, every parameter, every physical control and every external MIDI route. Each feature has an explicit status: SHARED, WEB-ONLY, FIRMWARE-ONLY, HOST REQUIRED, NOT IMPLEMENTED, HARDWARE PENDING or BLOCKED.

### Gate B — one vertical slice

Choose one low-risk parameter path per project:
- WebPlayer control changes canonical parameter state;
- same event vector changes the same state in native C;
- physical encoder changes the same parameter on FM-1;
- display reports the same value;
- deterministic DSP/audio output changes where applicable.

### Gate C — cross-target parity

Run the same input vectors against:
1. native C reference;
2. WASM module in the WebPlayer test harness;
3. target firmware adapter/host simulator;
4. physical hardware when available.

Record numeric tolerance, target hash and hardware evidence separately.

### Gate D — full feature parity

Only mark a feature complete when its control, state, runtime, display and required output edges pass. A browser screenshot, native compilation or DSP unit test alone cannot establish full feature parity.

### Gate E — target constraints

Before flashable claims: exact FM-1 board/MCU revision, vendor SDK/compiler/ABI, audio path, memory map, clock/block size, USB/BLE capability, display API, storage limits and recovery route are verified.

## 8. Technical references

- MDN, [WebAssembly concepts and C/C++ porting](https://developer.mozilla.org/en-US/docs/WebAssembly/Guides/Concepts): WebAssembly modules can be compiled from portable C/C++; browser APIs and DOM access require host-side JavaScript glue.
- MDN, [AudioWorklet](https://developer.mozilla.org/en-US/docs/Web/API/AudioWorklet): browser real-time audio processing runs in a separate Web Audio execution context.
- Emscripten, [Wasm Audio Worklets](https://emscripten.org/docs/api_reference/wasm_audio_worklets.html): C/C++ DSP can be compiled to WASM and run inside AudioWorklet.
- Emscripten, [portability guidelines](https://emscripten.org/docs/porting/guidelines/portability_guidelines.html): portable C/C++ still needs care around platform APIs, threading, SIMD and runtime assumptions.

## 9. Decision recommendation

Adopt **WebPlayer-first / shared-core-first** as the default architecture for new instrument features. Use FM Tune's C11 → WASM + native C approach as the reference implementation pattern. Migrate Moog incrementally from matched JS/C algorithms to C/WASM/native single-source DSP and shared control metadata. For Roland, define the semantic WebPlayer model and portable C sampler engine before growing the firmware UI.

Do not create a universal instrument engine. Create a small common FM-1 platform/control/validation foundation, while each project owns its own instrument engine, parameter map, patch/sample data and musical behavior.

This is an architectural recommendation and migration study only. No project implementation has been changed by this proposal.
