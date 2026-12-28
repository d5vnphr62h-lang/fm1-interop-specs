# WebPlayer-to-firmware transfer principle — 2026-12-28

**Status:** Cross-project engineering principle / design guidance. Not an implementation mandate, product specification, owner approval, or target certification.

## 1. Finding

A WebPlayer implementation must not be copied or ported one-to-one into native FM-1 firmware by default.

A WebPlayer can provide product discovery, a feature inventory, behavioral examples, DSP experiments, reference vectors, interaction prototypes, host-side tools and regression fixtures. It is not proof that its code structure, execution model, resource assumptions or user interface are suitable for the physical FM-1.

The correct transfer unit is normally the **validated behavior and its contract**, not the browser implementation.

This does not mean WebPlayer code is unusable. Individual algorithms, data structures, tests, fixtures or portable C modules may be reusable after source, dependency, target and runtime review. Reuse must be demonstrated component by component.

## 2. Why a one-to-one port is unsafe

The browser and the FM-1 differ in material engineering conditions:

- **Execution model:** browser event loop, WebAudio callbacks, workers and browser scheduling are not equivalent to firmware main-loop, ISR, DMA and target worker/core models.
- **Timing:** host performance and average CPU load do not prove the worst-case FM-1 audio-block deadline.
- **Memory:** browser heap capacity and garbage collection do not establish MCU RAM, pool, stack, DMA alignment or persistent-workspace feasibility.
- **APIs and dependencies:** WebAudio, Web MIDI, DOM, browser file APIs, IndexedDB, WebAssembly and browser permissions have no automatic firmware equivalent.
- **Concurrency and ownership:** JavaScript event sequencing or worker message passing does not prove safe ownership/publication of mutable C state across firmware contexts.
- **I/O and transport:** browser MIDI/audio/file paths differ from actual FM-1 USB, BLE, physical audio, storage and BSP interfaces.
- **Physical interaction:** browser layout, pointer/touch controls or desktop keyboard do not prove that the 240×240 display, physical buttons, encoders and 27-key keyboard expose the same functions meaningfully.
- **Product constraints:** internal storage, sample cache, firmware update/recovery and hardware revisions can materially change feasibility.

## 3. Correct transfer model

For each WebPlayer feature or module:

1. **Inventory behavior.** Record the user-visible function, state transitions, parameter semantics, failure behavior and dependencies.
2. **Separate behavior from implementation.** Identify the invariant contract independently of DOM, WebAudio, browser APIs, host storage and transport adapters.
3. **Classify portability.** Mark each element as portable algorithm/data model; portable source with target assumptions to remove or verify; firmware-specific adapter required; host/browser-only utility; hardware-dependent/unresolved; or intentionally not planned for firmware.
4. **Re-implement or adapt at the correct boundary.** Use the actual pinned FM-1 platform, BSP, toolchain, audio callback, memory map and physical controls.
5. **Verify independently.** Require host tests for logic, target compile/link for target compatibility, target measurements for timing/memory and physical acceptance for actual controls/transports/audio.
6. **Close the parity record.** Give every feature a firmware disposition and evidence reference. A feature may be host-only when justified; it must not silently disappear or be called firmware-ready merely because it works in the WebPlayer.

## 4. What may be shared

Prefer sharing:
- versioned behavioral contracts and parameter definitions;
- deterministic reference vectors and expected state transitions;
- portable algorithms after target review;
- data formats and validation rules;
- test fixtures and differential tests;
- explicit error, overflow, reconnect and recovery semantics.

Do not assume the following are directly shareable:
- browser UI or browser scheduling;
- WebAudio graph and callback design;
- browser MIDI/file/storage adapters;
- worker/thread ownership assumptions;
- browser memory and timing budgets;
- host-only diagnostics or convenience features.

A shared contract does not require identical code. Identical source code does not establish behavioral parity if platform adapters, scheduling or state ownership differ.

## 5. Evidence rules

Distinguish WebPlayer/host tests, source portability review, host-native tests of portable code, FM-1 target compile/link, target timing/memory measurement and physical acceptance. No evidence class substitutes for a later one. WebPlayer tests, WASM tests, emulator results and host benchmarks do not prove FM-1 physical runtime behavior.

Every claim must identify repository, exact commit, platform/BSP/toolchain pins, build configuration and evidence boundary where applicable.

## 6. Project application

This repository records the generic principle only. Concrete findings and test matrices belong in the product repositories:

- **FM1UNE / FM Tune:** portable DSP versus browser-only audio/input, firmware runtime ownership, callback deadlines, target memory and physical control access.
- **Moog Modeler 55:** System 55 engine behavior, oscillator/filter/envelope implementation, target audio execution and the physical FM-1 control/display model.
- **Roland S-760 × FM-1:** sampler object lifecycle, PCM playback, sample residency/streaming, external library management, bounded storage and physical sampler controls.

Each project must independently determine which parts of its WebPlayer are portable, adaptable, host-only, or not yet supported. This document does not approve any product implementation or establish parity for any project.

## 7. Governance

Documentation-only cross-project finding. No code changes, branch merges, PR updates, firmware flashing, deployment, license changes or hardware modification are authorized.
