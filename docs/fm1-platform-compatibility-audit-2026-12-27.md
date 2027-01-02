# FM-1 Platform Compatibility Audit — 2026-12-27

**Status:** source/documentation audit; proposed architecture direction only. No platform migration, product-code change, merge, licence change or firmware flash is authorized.
**Central workstream:** Interspecs PR #19, branch `draft/central-validation-hub`.
**Purpose:** Determine whether Moog Modeler 55, Roland S-760 × FM-1 and FM Tune can share one FM-1 Foundation without assuming that their current firmware bases expose the same ABI.

## 1. Executive conclusion

The three projects do **not** currently share one firmware platform ABI.

- **Moog Modeler 55** selects `charlesvestal/fm1-base`, pinned at `aa9042691c1a51c9c0360a708e9f94196cbd4e8b`. Its target app uses the fm1-base application contract (`app_render`, `app_input_only`, `plat_midi_*`, and the fm1-base display/storage APIs).
- **Roland S-760 × FM-1** has a source-level integration slice written against the **Dinghy/Felucca/SLOOP-style API** (`app_audio`, `app_main`, `platform_poll`, `fm1_input_edges`, `fm1_enc_take`, `lcd_fill`, `draw_text_box`, `midi_get`, `midi_send`). Its current audio callback is deliberately silent. The repository's platform-verification document explicitly says the exact Dinghy upstream commit still needs to be pinned and compiled.
- **FM Tune / FM1UNE** has a portable C11 runtime and native firmware adapter scaffold, but its own README says the vendor FM-1 SDK/audio HAL is not present and no flashable target firmware exists.

Therefore a shared Foundation should **not** initially be a single copied HAL or a common firmware application framework. It should begin as a platform-neutral contract layer plus separately verified backends/adapters. The current platform implementations remain product-owned until ABI and licence compatibility are demonstrated.

## 2. Source baselines inspected

| Project | Source identity inspected | Platform evidence | Status |
|---|---|---|---|
| Moog Modeler 55 | PR #150 HEAD `373528928e3bdb6e2ca0eb0918e711fe61a0dc7f` | `docs/FIRMWARE_PLATFORM_DECISION_2026-12-18.md`, `firmware/README.md`, `firmware/build.sh`, `firmware/app/app.c` | fm1-base pinned; target package build exists; physical parity is not established |
| Roland S-760 | PR #29 HEAD `40b117ddb6ad97edd7767ce876bd06d5a1402b57` | `docs/fm1-platform-verification-and-p0-p1-patch.md`, `firmware/fm1/s760_fm1_app.c` | Dinghy-style API source scaffold; no target build or physical validation in that audit |
| FM Tune | PR #24 HEAD `4e2fb66d975e3582a6f651f927b0029c3156b713` and current README/firmware scaffold | `README.md`, `firmware/README.md`, `firmware/portable/fm1_firmware_runtime.h/.c`, `docs/FEATURE_PARITY.md` | Portable C/WASM/native adapter; no verified vendor HAL or flashable target |

These are separate source baselines. Do not treat results from one branch or platform as evidence for another.

## 3. Platform comparison

| Contract area | Moog: fm1-base pinned baseline | Roland: Dinghy-style baseline | FM Tune current state |
|---|---|---|---|
| App entry points | `app_render(int32_t *lr, uint32_t n, uint32_t master_q12)`; `app_input_only()` | `app_audio(int32_t *out, uint32_t n)`; `app_main()`; `platform_poll()` | Hardware-independent C runtime API only |
| Audio block | Project decision records 256 stereo frames at 44.1 kHz | Dinghy API documents 256 stereo frames at 44.1 kHz | DSP functions operate on float samples / explicit sample-rate calls; no HAL block contract |
| Sample representation | fm1-base path is 24-bit/Q23-oriented; app receives master gain as a callback argument | Dinghy API documents signed Q15 values in int32 words; platform applies MASTER after app audio | No verified target conversion, clipping, channel layout or master-gain ownership |
| Real-time ownership | Main-loop input and audio-render separation; M55 implements SPSC queues and a pinned single-core assumption | Audio interrupt callback plus main loop; platform polling must be frequent; no blocking work in audio callback | Portable DSP/runtime is separate from task scheduling, DMA and device audio lifecycle |
| Physical input | 27 keys, 14 buttons, seven encoders, MASTER; accessed through fm1-base platform API | Same physical panel class; named `BTN_*`, `ENC_*`, key bitmask and edge/detent functions | Physical map not verified; adapter not present |
| Display | 240×240 TFT through fm1-base platform; screen-reader and host/browser-emulator facilities | 240×240 TFT; drawing primitives and RAM canvas; Dinghy API documents DMA strip redraw and optional `LCD_IDLE` callback | No physical display/HAL implementation |
| MIDI | M55 app uses `plat_midi_in`, `plat_midi_in_from`, `plat_midi_send`; selected profile uses USB/BLE and TRS input | Dinghy API documents USB-MIDI and TRS MIDI input, USB-MIDI output; app drains messages from main loop | No USB/BLE target transport implementation |
| Storage | fm1-base object store and app-specific A/B records; M55 uses platform objects and schema-versioned records | Settings, blobs and slots; CRC/length records; sector erase can hold interrupts off for about 50 ms | No FM-1 flash map, preset persistence or storage HAL |
| Host validation | Host simulator and browser emulator can run the same fm1-base app | Dinghy host test runs the app and produces WAV plus screen PNGs | Native C and WASM tests validate portable DSP/runtime, not FM-1 panel or TFT |
| Build integration | Pinned fm1-base + felucca-bsp submodule, JieLi toolchain and AC79 SDK assets | Felucca/SLOOP/Dinghy unity/single-translation-unit arrangement and JieLi toolchain/AC79 SDK | Host C11/WASM build only; no verified vendor target |
| Licence boundary | fm1-base and felucca-bsp are MPL-2.0 at the selected baseline; app's own source/licence remains separate | Dinghy/Felucca/SLOOP-derived platform is GPL-3.0-only | Project DSP licence and future platform linkage need independent review |

### 3.1 Audio ABI is not interchangeable

The fact that two platforms both render 256 stereo frames at 44.1 kHz does **not** make their audio contracts ABI-compatible.

The M55 platform decision describes a callback with an explicit `master_q12` input and a 24-bit render path. Dinghy's API describes Q15 samples in int32 containers and applies MASTER after the app callback. The adapter must therefore explicitly define:

- input/output sample format and numeric full scale;
- channel order and interleaving;
- master gain ownership and exact gain stage;
- saturation/clipping behavior;
- sample-rate and block-size negotiation;
- callback context, interrupt priority and worst-case deadline;
- parameter/event handoff and buffer ownership.

A shared DSP core can remain float or use its canonical fixed-point representation internally, but every backend needs a measured, tested conversion boundary. Never reinterpret Q15 samples as Q23 or apply master gain twice.

### 3.2 Similar panel geometry does not establish a shared control ABI

The FM-1 hardware has the same broad physical control set across these bases, but the app-facing API and event semantics differ. The shared Foundation should define semantic events such as:

- `KEY_DOWN(note, velocity, source)` / `KEY_UP(...)`;
- `BUTTON_PRESS(control_id)` / `BUTTON_RELEASE(control_id)`;
- `ENCODER_DELTA(encoder_id, signed_detents)`;
- `MASTER_VALUE(raw_or_normalized)`;
- `DISPLAY_STATUS` and parameter feedback snapshots.

Each platform backend must translate its own raw IDs, debounce/edge behavior, detent accumulation and MASTER handling into those events. The shared contract must not hard-code Dinghy's enum values or assume fm1-base's event API is identical.

### 3.3 Display compatibility must include lifecycle and DMA semantics

A shared semantic page model is viable; a shared low-level drawing implementation is not yet demonstrated.

Dinghy exposes direct LCD drawing functions and a canvas API, with asynchronous DMA strip transfer and an optional idle hook so MIDI/key input continues during redraw. fm1-base exposes its own screen/platform facilities and also supplies a host simulator/browser emulator. The Foundation must specify:

- logical display dimensions, orientation, safe bounds and pixel format;
- page/state snapshot ownership;
- redraw invalidation and frame budget;
- whether drawing/blitting is synchronous or DMA-backed;
- how input servicing continues during display transfer;
- font metrics, clipping and text truncation policy;
- display error/status behavior.

The semantic UI model can be shared, but each renderer remains platform-specific. A browser emulator that renders the firmware's 240×240 screen is not the same thing as the complete 1200×675 WebPlayer chassis. Both views must be tested separately.

### 3.4 Storage and recovery are hard platform boundaries

Do not share flash addresses, object IDs, record formats, update loaders, rescue sequences or package identities across backends. fm1-base and Dinghy have different storage APIs and update paths. The FM-1 Foundation may define abstract operations (read/write versioned record, atomic commit, backup/restore capability, recovery status), but each backend must implement and validate them against its own pinned platform and exact device.

The FM-1 physical install/recovery path remains a separate owner-approved gate. No platform comparison authorizes a flash.

## 4. Important architectural opportunity: fm1-base has a same-app preview path

The public fm1-base project documents a host simulator and browser emulator that run the same firmware app, in addition to the physical target. This is a useful candidate for a repeatable firmware-screen/control preview before hardware access.

However, this does **not** automatically turn the full WebPlayer into the firmware UI. It previews the firmware app's own platform-rendered interface. Our desired product architecture still needs a shared feature/parameter/page model and two distinct renderers:

1. full WebPlayer renderer (the 1200×675 chassis and complete browser controls);
2. physical TFT renderer (240×240, operated by the FM-1 panel).

The same model and application state must drive both. The fm1-base emulator can be an additional third verification surface for its own backend, not a substitute for WebPlayer parity or physical panel testing.

## 5. Foundation design decision recommended by this audit

**Do not select a single existing platform as the universal Foundation yet.** Approve only the following architecture direction for the next design stage:

### Layer A — Platform-neutral instrument contracts

Owned centrally as specifications and conformance fixtures, not as a copied hardware implementation:

- semantic parameter/feature registry;
- normalized event and source-ownership model;
- audio block contract (sample format declared per backend, timing, ownership, reset, clipping);
- control/page/navigation model;
- display snapshot and renderer contract;
- MIDI transport-neutral message/event contract;
- versioned preset/state serialization contract;
- diagnostics/telemetry and capability declaration;
- conformance tests and evidence labels.

### Layer B — Backend adapters, owned or adopted explicitly by each product

- **fm1-base backend:** Moog's existing pinned backend is the reference implementation candidate; review its API pin before reuse.
- **Dinghy/Felucca backend:** Roland's current source target; keep it isolated until the exact upstream commit, licence, API and target build are pinned and reviewed.
- **FM Tune backend:** remains absent; implement only after a platform choice and hardware/API review are approved.

The backend contract must not expose vendor structs, flash addresses, interrupt details or display implementation types to the portable instrument core.

### Layer C — Instrument-specific portable cores

- M55 synth engine remains M55-owned.
- FM Tune DSP/runtime remains FM Tune-owned.
- Roland S-760 object model, sampler and DSP remain Roland-owned.

No universal DSP engine is proposed. Only algorithms that are genuinely identical may be shared, with independent tests and provenance.

## 6. Provisional platform recommendation

For a future common FM-1 backend, **fm1-base is the leading candidate to evaluate first**, not a final selection. Reasons:

1. M55 already uses it successfully for a target package build at a pinned commit.
2. It is MPL-2.0 and based on the separately MPL-2.0 felucca-bsp hardware layer, reducing licence coupling compared with a direct Dinghy/Felucca GPL platform dependency.
3. It provides host and browser emulation of the same firmware app, which is valuable for UI/control regression.
4. It has a broader documented platform surface, including BLE MIDI, USB audio and TRS/USB MIDI paths.

Reasons not to declare it universal yet:

- its API is beta and explicitly expected to change before 1.0;
- Roland's current Dinghy-style source is not ABI-compatible and would need a deliberate backend port;
- FM Tune has not built against it;
- audio sample format/master-gain semantics, storage, display lifecycle, timing and transport capabilities need exact pin-level conformance tests;
- the user's project-specific licence constraints must be reviewed before linking any platform source.

Dinghy remains a useful documented reference for the FM-1 panel/audio/display behavior and for host WAV/PNG tests. It is not automatically a reusable neutral Foundation.

## 7. Required next audit actions

1. **Pin Roland's Dinghy baseline:** record the exact upstream repository commit and all source/submodule/licence identities; compare the source against the current app wrapper. Do not copy upstream code.
2. **Inspect fm1-base at the exact M55 pin:** extract the exact `include/plat.h`, `fm1b_config.h`, display API, audio API and store API from `aa9042691c1a51c9c0360a708e9f94196cbd4e8b`; do not rely on current `main` documentation.
3. **Create a backend conformance matrix:** audio format/gain, block timing, input semantics, display DMA/lifecycle, MIDI endpoints, storage atomicity, crash/recovery and build identity.
4. **Build host-only adapter probes:** one small app per backend proving a normalized key, encoder, button, parameter update, display snapshot and deterministic audio block. No flash.
5. **Choose the Foundation API only after both backends pass the same semantic fixtures.**
6. **FM Tune platform selection:** compare fm1-base against the portable adapter's RAM/CPU/audio assumptions; do not begin vendor HAL work until this decision is reviewed.
7. **Roland platform decision:** either keep the Dinghy backend and implement the neutral adapter, or propose a separate fm1-base migration. Do not silently switch bases.

## 8. Acceptance and governance

The audit is **PARTIAL / SOURCE-VERIFIED**. The platform API differences above are supported by the project source and public platform documentation. The exact fm1-base pinned header extraction, exact Dinghy commit pin, all three backend conformance probes, physical TFT behavior and target worst-case audio measurements remain **OPEN / UNVERIFIED / HARDWARE-PENDING** as appropriate.

This document changes no product repository, firmware, platform dependency, licence, branch protection, release or device state. It does not merge PR #19. It does not authorize firmware flashing.

## 9. References

### Project source baselines
- Moog M55 platform decision: https://github.com/d5vnphr62h-lang/moog55/blob/373528928e3bdb6e2ca0eb0918e711fe61a0dc7f/docs/FIRMWARE_PLATFORM_DECISION_2026-12-18.md
- Moog M55 firmware platform README: https://github.com/d5vnphr62h-lang/moog55/blob/373528928e3bdb6e2ca0eb0918e711fe61a0dc7f/firmware/README.md
- Roland platform verification: https://github.com/d5vnphr62h-lang/rs760-for-fm1/blob/40b117ddb6ad97edd7767ce876bd06d5a1402b57/docs/fm1-platform-verification-and-p0-p1-patch.md
- Roland firmware integration slice: https://github.com/d5vnphr62h-lang/rs760-for-fm1/blob/40b117ddb6ad97edd7767ce876bd06d5a1402b57/firmware/fm1/s760_fm1_app.c
- FM Tune firmware scaffold: https://github.com/d5vnphr62h-lang/fm1une/blob/main/firmware/README.md
- FM Tune feature parity: https://github.com/d5vnphr62h-lang/fm1une/blob/main/docs/FEATURE_PARITY.md

### Public platform documentation
- fm1-base: https://github.com/charlesvestal/fm1-base
- Dinghy API: https://github.com/zvenson/dinghy/blob/main/docs/API.md
- FM-1 firmware developers' wiki — Choosing a Base: https://fm1-dev.github.io/wiki/Choosing-a-Base.html
- FM-1 firmware developers' wiki — Programming Guide: https://fm1-dev.github.io/wiki/Programming-Guide.html
- FM-1 firmware developers' wiki — Getting Started: https://fm1-dev.github.io/wiki/Getting-Started.html

