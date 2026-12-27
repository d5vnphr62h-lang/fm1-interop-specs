# FM-1 Firmware Patterns Field Study — 2026-12-27

**Status:** research / source inspection only. No product implementation, platform migration, dependency change, merge, licence change or firmware flash.
**Research home:** `fm1-interop-specs`, Draft PR #19, branch `draft/central-validation-hub`.
**Research rule:** projects may and should retain different hardware layers where their requirements call for them. This study does not recommend a universal HAL.

## 1. Executive findings

The strongest practical references are not one single firmware. Different projects solve different parts of the problem particularly well:

1. **FM-1 platform and recovery:** `fm1-base`, `felucca-bsp`, `Dinghy`, `Felucca` and M-VAVE's `FM1 Open`.
2. **Portable firmware core, browser simulator and physical panel parity:** Jake Handy's `h1` is an especially relevant implementation to study closely.
3. **Modular instrument/voice/DSP architecture:** Mutable Instruments `Plaits` and its related firmware family.
4. **Mature sample streaming architecture:** `LinuxSampler`; on the FM-1 itself, Optimist's SD-streaming work is the closest target-specific reference.
5. **Product-level FM-1 UX, sequencing, persistence and recovery:** `Optimist`, `OG Synth`, and `h1` each provide useful, different lessons.

The right conclusion is **selective adoption**: learn from the implementations and port only the relevant pattern into each project, preserving its own platform and instrument architecture.

## 2. FM-1-native references: what has actually been demonstrated

### 2.1 fm1-base and felucca-bsp — the platform layer

The FM-1 developer wiki describes `felucca-bsp` as the chip/board layer and `fm1-base` as a platform above it, with device, host simulator, browser emulator, build and installer paths. The platform interface is deliberately broad and optional: only requested platform facilities are compiled into a given app.

Useful patterns:
- Hardware register access belongs in the BSP/device layer, not product/application files.
- Build-time checks prohibit direct hardware/register access from application sources.
- The same app can be built for physical hardware, a host simulator and a browser emulator.
- Toolchain and downloaded assets are hash-pinned.
- Platform capabilities are selected in a project manifest rather than scattered compile-time guesses.
- Firmware package identity, update loader and install/recovery path are part of the platform contract, not afterthoughts.

**Adoption:** M55 already uses a pinned fm1-base baseline. Do not disturb that working baseline without a concrete reason. Roland and FM Tune can evaluate fm1-base independently, but are not required to migrate to it.

Sources: FM-1 wiki, “Choosing a Base”, “fm1-base as a Base”, “Programming Guide”.

### 2.2 Dinghy — the smallest documented working FM-1 firmware

Dinghy is a useful reference because it strips a working FM-1 firmware down to a small application while retaining boot, rescue, update, USB-MIDI, USB audio, panel, display and settings. Its project documentation reports physical tests of install, MIDI input, four-voice playback, USB audio at 44.1/48 kHz, keys, screen, flash settings and return to another firmware.

Useful patterns:
- Keep the platform plumbing stable and the instrument app small.
- Make the audio callback short and deterministic; do no flash, display or waiting there.
- Poll the platform frequently from the main loop to service USB and watchdog.
- Read panel state and MIDI in the main loop.
- Treat flash erase as a disruptive operation: save only when all voices and release tails are silent.
- Keep the recovery/update path available in every release.

**Caution:** Dinghy is GPL-3.0-only and its platform contract is not the same ABI as fm1-base. It is an excellent reference and possible base for a GPL project, not a neutral code donor.

Source: Dinghy README and `docs/API.md`.

### 2.3 h1 — strongest reference for one core, two renderers, simulator and physical panel parity

Repository inspected: `jakehandy/h1`, HEAD `144e131c909aeb47dbd3bfa72fbbc2de2a3383e9` (MIT; built on fm1-base).

This is one of the most directly applicable references for our firmware-first direction.

Its architecture document makes the key boundary unusually clear:
- `core/` is portable C99, single-precision float, no libc and no malloc.
- The same portable core is used by the physical FM-1 app, a WASM/browser simulator and a host test runner.
- The device/browser ports only translate bytes: panel input in, audio frames, LED state and changed display rectangles out.
- UI input reaches the audio engine through a small single-writer event queue.
- The audio engine publishes a snapshot for the display to read; the display does not inspect mutable voice internals.
- Each instrument implementation contains both its sound/render behaviour and its drawing function, but the platform port remains separate.

**Display pattern worth adopting:** h1 renders into an 8-bit 240×240 logical framebuffer, compares it with the previous frame in 8-pixel tiles, and sends only changed rectangles. It transfers bounded 20-row bands using two buffers. Drawing and LCD DMA sending overlap; the firmware measures drawing time and send time separately. This is a much better reference than clearing and redrawing the entire 240×240 screen every frame.

**Parallel rendering pattern worth studying:** h1 splits independent voices across the FM-1's second core. The voice render contract prohibits one voice from mutating state another voice reads. A host test runs the same sequence on one core and two real host threads, hashes the resulting audio sections and compares them. This is a concrete determinism/data-race gate, not merely a speed benchmark. The firmware also has a fallback to one core if the platform's core check fails.

**Observability pattern:** h1 exposes measured audio block load, draw/send duration, peak values, transferred bytes/rectangles and stack watermark. The release checklist distinguishes host/CI evidence from physical installation and functional testing.

**Caution:** h1's architecture is an implementation reference, not a mandate to use its complete synth engine. Its no-malloc portable core, explicit adapter, snapshot model, dirty-rectangle display, deterministic parallelism tests and release checklist are the valuable patterns.

Sources: h1 `docs/ARCHITECTURE.md`, `app/app.c`, `tests/cores.c`, `docs/RELEASE-CHECKLIST.md`.

### 2.4 Optimist — deep FM-1 product engineering, SD streaming and resource accounting

Repository inspected: `w0ts/optimist`, HEAD `209c1f7fc9e443b0552cf80447cb45c07b2c65a7` (GPL-3.0-only).

Optimist is a modular FM-1 firmware with a builder, browser simulator, installer, editor/librarian, sequencer, multiple engines/effects, MIDI and optional SD-card mode. It is valuable not because every feature fits our products, but because its design notes expose real resource trade-offs and operational edge cases.

Important patterns:
- A live flash/RAM cost model is used when selecting engines, effects and features.
- The builder rejects combinations that do not fit measured or budgeted memory.
- Storage is treated as an explicit memory-allocation problem: projects, presets, samples, effects buffers and voice count all compete for constrained RAM/flash.
- The SD streaming implementation uses preloaded sample heads and per-voice ring buffers.
- SD I/O is performed in the main loop, never in the audio interrupt.
- Refill scheduling chooses the stream with the least time remaining.
- Card reads are bounded into short runs; timeouts abort the read, return the bus to the display and retry after backoff.
- CRC failures can be retried at a lower clock; repeated failures mark the card unavailable.
- When a stream runs dry, the voice fades rather than blocking the audio callback.
- The screen is given time on the shared bus between short card runs, but audio starvation is prioritized over display smoothness.
- Resource allocation is planned as a whole; if the full set of required rings/heads does not fit, the card-sample configuration is refused rather than silently giving some voices smaller buffers.

**Applicability to Roland:** the FM-1's built-in flash is too small for a full S-760 library. The FM-1 user setup does not include an SD-card expansion, so Optimist's SD driver cannot simply be transplanted. However, the scheduling, head preload, bounded refill, per-voice ring, starvation detection, voice fade and explicit refusal model are directly relevant to any future external sample-source adapter. The external transport still needs its own bandwidth, latency, disconnect and buffer-underrun proof; this research does not establish that USB or BLE can carry the desired sample stream.

**Applicability to M55/FM Tune:** the cost model and explicit workspace budgeting are useful even without samples. They can prevent features/voices/effects from being enabled beyond measured target capacity.

Sources: Optimist `docs/SD-MODE-DESIGN.md`, `firmware/src/storage/sd/sd_stream.c`, `sd_stream_plan.c`, `firmware/src/core/audio.c`, builder documentation.

### 2.5 OG Synth — release behaviour and safe persistence

OG Synth provides useful examples of product-level persistence behaviour:
- changes are saved after the sequencer stops and the sound has died away, rather than erasing flash during active playback;
- the user is told when data is not yet saved;
- updates preserve user data where supported and the installer offers backup/restore paths;
- newer flash-chip support is handled explicitly rather than assumed from the older unit revision;
- its release notes describe controlled changes to sound behaviour and CPU use, including making the same samples cheaper to play.

**Adoption:** each product should have explicit “dirty / saving / saved / failed” state and a documented save trigger. A save request must not be confused with a completed durable write.

Source: OG Synth public product documentation and its update/persistence notes.

### 2.6 M-VAVE FM1 Open — reference for the official SDK/RTOS route

FM1 Open is useful for understanding the vendor's own application model, its RTOS and its bundled binary engine SDK. It demonstrates that a project can choose a different execution architecture from the Felucca bare-metal family.

**Adoption:** use it as a comparison/reference when an FM-1 feature is only exposed through the vendor SDK (for example Bluetooth audio or a particular USB/BLE role). Do not assume its binary SDK is portable, source-auditable or freely reusable. Its platform constraints, licensing exception, build environment and proprietary engine boundary need to be recorded per feature.

Source: FM-1 developer wiki “Choosing a Base” and “Known Projects”.

## 3. Proven embedded audio/DSP references beyond the FM-1

### 3.1 Mutable Instruments Plaits — voice orchestration and modular engines

Repository inspected: `pichenettes/eurorack`, HEAD `f4cfa7697095a28d292bff758beb51deb49b5a86`. Plaits is MIT-licensed.

Useful architecture patterns:
- A single Voice layer owns trigger interpretation, note/modulation processing, envelopes, engine selection and post-processing.
- Individual engines implement sound generation behind a common render interface.
- Engine registration carries per-engine output-gain/post-processing metadata.
- Engines share a bounded scratch-memory allocator when only one engine is active at a time; the allocator is reset between engine initializations to avoid reserving the sum of all engine workspaces.
- Trigger latency is compensated with a short delay line where trigger and pitch sources can arrive with different timing.
- The post-processor handles LPG/envelope behaviour and converts engine output into the device's final audio format.
- User-data loading is tied to engine changes and explicit data-transfer completion.

**Applicability to M55:** study the separation between voice orchestration, engine implementations, modulation application and post-processing. It is a useful model for a modular System 55 with VCO, mixer, filter, envelope, VCA and modulation modules. Do not copy Plaits' Eurorack trigger/CV assumptions wholesale; FM-1's controls and MIDI event model differ.

**Applicability to FM Tune:** useful examples of parameter modulation, block-rate processing and DSP component isolation. The existing FM Tune pitch-correction pipeline remains its own domain and must not be replaced with a macro-oscillator architecture.

**Licence:** MIT permits reuse subject to preserving copyright and licence notices, but every imported file and dependency must still be audited.

Sources: Mutable Instruments `plaits/dsp/voice.cc`, `plaits/plaits.cc`, architecture notes.

### 3.2 LinuxSampler — mature sampler backend and streaming model

LinuxSampler's published design explicitly separates the sampler engine from its user interface. The engine owns MIDI events, voices, sample playback and audio rendering; frontends send requests and display engine state. Its sample-streaming design uses a disk thread to refill per-voice lock-free ring buffers. The initial attack portion of a sample is cached in RAM so a note can start immediately; the remainder is streamed asynchronously.

**Applicability to Roland:** preserve a clear separation between:
- S-760 object model and editing UI;
- MIDI/performance/patch/partial voice allocation;
- sample-source provider;
- decoder and resampler;
- real-time voice playback;
- storage/library host.

The real-time audio path should never wait for the external host, file system or sample decoder. A source-provider task should own transport and refill. Every active voice needs a bounded buffer and a defined starvation policy. Note start should use a preloaded attack/head or a guaranteed ready window.

**Limit:** LinuxSampler targets a host OS with disk threads and much more memory. It is an architectural reference, not an embedded library to port directly.

Sources: LinuxSampler “About” and its published “streaming samples from disk” architecture diagram.

## 4. Cross-project practices worth adopting

These are patterns, not a common hardware layer. Each project can implement them in its own idiomatic platform.

| Practice | Proven reference | Why it matters | Candidate projects |
|---|---|---|---|
| Same portable application core on device and simulator | h1; fm1-base | Prevents browser and firmware behaviour drifting | M55, FM Tune; Roland where practical |
| Explicit platform adapter boundary | h1; fm1-base; Dinghy | Keeps hardware-specific calls out of instrument logic | All three, each with its own backend |
| Main-loop event queue / audio-owned state | h1; fm1-base; LinuxSampler | Prevents UI/MIDI tasks mutating DSP state concurrently | All three |
| No allocation or blocking I/O in audio callback | Plaits, Optimist, Dinghy | Protects audio deadlines | All three |
| Peak render time and dropout counters | FM-1 Performance wiki; h1 | Average CPU hides rare deadline misses | All three |
| SRAM placement of hot audio code | FM-1 measured DUB-1/Felucca/FM1 Open work | XIP/cache contention can cause jitter/dropouts | M55, Roland, FM Tune after target profiling |
| Explicit voice ownership and deterministic voice stealing | h1; Plaits; LinuxSampler | Prevents orphaned notes, shared-state races and stuck voices | M55, Roland, FM Tune |
| Dirty-rectangle display and double-buffered transfer | h1 | Keeps the 240×240 screen responsive without full redraws | All projects with a TFT UI |
| Versioned persistence and save-after-silence | Dinghy; OG Synth | Protects audio and stored user data | All three |
| Crash record, watchdog and safe/recovery mode | fm1-base; Felucca family; h1 | Makes bad firmware recoverable and diagnosable | Each firmware backend |
| Build identity shown in diagnostics | h1; FM-1 performance guidance | Ensures a hardware report maps to an exact binary | All three |
| Capability and memory-budget manifest | fm1-base; Optimist | Makes optional features and resource costs explicit | All three |
| One-core/two-core output equivalence test | h1 | Makes parallel DSP a tested optimization rather than a new source of sound drift | M55 or other multi-voice project if second core is used |
| Transport backpressure that preserves Note Off | h1 | Prevents stuck notes when output queues fill | All projects with MIDI output |
| Explicit external-source starvation policy | LinuxSampler; Optimist | Prevents storage/network delays from blocking sound | Roland |

## 5. Project-specific research priorities

### 5.1 Moog Modeler 55 / M55 Pocket

**Keep:** the existing fm1-base pinned platform and firmware-first product direction. Do not migrate to Dinghy just to align with Roland.

**Study/adopt candidates:**
1. h1's portable-core/host-simulator/WASM/device boundary for firmware-to-WebPlayer parity.
2. Plaits' Voice → engine → modulation → post-processing separation for modular synthesis.
3. h1's event queue and immutable/published render snapshots for control/UI/audio separation.
4. h1's dirty-rectangle display transfer for the 240×240 FM-1 display.
5. FM-1 performance guidance and DUB-1 SRAM measurements before adding voices, ladder filters, oversampling or effects.
6. h1's one-core/two-core equivalence test if the M55 renderer is parallelized.

**Do not copy blindly:** Plaits' whole voice, its CV semantics, or a full engine collection. The System 55 signal path and module interactions must remain the product's own model. Existing M55 acceptance gates (JS/C numerical parity, 65–1000 Hz pitch coverage, RMS/voicing fixtures, meter semantics, iOS performance, RAM ownership and exact-HEAD CI) remain controlling requirements.

### 5.2 Roland S-760 × FM-1

**Keep:** separate project, separate Dinghy-style platform slice until its own target decision is made, and the Roland hierarchy Volume → Performance → Patch → Partial → Sample. The project is an S-760 sampler emulation, not a WAV player.

**Study/adopt candidates:**
1. LinuxSampler's separation of sampler backend from UI/frontend.
2. LinuxSampler's per-voice streaming rings, attack-head cache and asynchronous source/refill architecture.
3. Optimist's bounded SD read runs, least-time-left refill priority, timeout/backoff, CRC retry, dry-stream accounting and fade-on-starvation policy.
4. h1's panel-to-core adapter and dirty-rectangle display renderer.
5. Dinghy's minimal app/platform boundary and explicit audio callback restrictions.
6. Roland's original S-760 documentation for the actual Volume/Performance/Patch/Partial/Sample semantics, rather than inventing a simplified hierarchy.

**Open engineering question:** how an external phone/computer sample host will deliver PCM or compressed blocks with sufficient throughput and predictable latency over a supported FM-1 connection. USB-MIDI SysEx and BLE-MIDI are control transports, not evidence of a suitable continuous PCM stream. This needs a separate transport feasibility study and measured prototype before choosing the sample-source protocol.

**Do not copy blindly:** Optimist's SD driver, because the current FM-1 setup has no SD expansion; nor LinuxSampler's desktop threading/memory assumptions.

### 5.3 FM Tune / FM1UNE

**Keep:** the firmware-first direction and the existing portable pitch-correction DSP/runtime as the product's source of truth. Do not force the M55 or Roland platform architecture into it.

**Study/adopt candidates:**
1. h1's portable C core and byte-only hardware/browser ports.
2. FM-1 performance profiling of worst-case audio blocks, including flash/XIP effects.
3. Plaits' modulation and block-rate parameter handling where it genuinely applies.
4. explicit separation of input RMS, monitor RMS and output/record bus RMS (already in the project's acceptance matrix).
5. deterministic source ownership, bounded queues and explicit resynchronization for USB/BLE/MIDI input.
6. a firmware-driven WebPlayer snapshot/control contract so the WebPlayer emulates verified firmware behaviour.

**Do not copy blindly:** synth voice allocation or Plaits' engine model; FM Tune is a pitch-correction/audio-processing instrument with different latency, detector and input requirements.

## 6. Important FM-1 hardware lessons from the community field evidence

The FM-1 community developer wiki is unofficial, but it consolidates upstream code inspection and measurements. Treat each statement according to its evidence tag and re-verify against the exact platform commit used by a project.

### 6.1 Audio timing and XIP/cache effects

The platform family runs audio in a DMA half-buffer interrupt; panel scanning/USB polling may run in a higher-priority timer interrupt; slow UI/storage work belongs in the main loop. Audio block size differs by base (128 or 256 frames), so latency and deadline differ.

A published DUB-1 A/B test on one FM-1 measured the same hot DSP path in flash versus SRAM. Moving a 55 KiB hot path into SRAM reduced peak block time by 6–35% across tested patches and eliminated observed dropouts in that run. The same source warns that host profiling does not predict target timing and that serial DSP chains can behave very differently from desktop estimates.

**Action:** do not assume the FM-1 CPU is adequate based on average load or host benchmarks. Every candidate firmware should record target-side peak audio time, dropout count and stage breakdown under worst-case polyphony/effects/UI/MIDI load. SRAM placement is a candidate optimization only after measurement and RAM budget review.

### 6.2 64-bit arithmetic and compiler/target hazards

The community documentation records a PI32v2 64-bit multiply/load erratum and known compiler/linker pitfalls, including unsupported 64-bit division helpers in some integer-only builds. It also documents an optimization-level change that broke USB endpoint polling in one platform version.

**Action:** preserve project-specific build flags; inspect ELF/map/disassembly and undefined helper references; test USB/MIDI after compiler/optimization changes. Do not “optimize” a proven build profile casually.

### 6.3 Physical display revisions

The FM-1 screen is 240×240 RGB565 on an ST7789-class controller. Newer FM-1 units with a newer panel revision may show washed-out colours or a blank screen when firmware uses only the older minimal ST7789 initialization. The full initialization sequence and SPI clock matter.

**Action:** every display implementation must record panel init revision and test on old/new physical units where available. A correct host screenshot does not validate physical colour calibration or controller initialization.

### 6.4 Input scan timing

The panel has 27 keys, 14 buttons, seven encoders and MASTER. Matrix scanning can be polled or performed incrementally from a timer interrupt. A scan timer with higher priority than audio prevents key/encoder scanning from stuttering during a long render. Lower scan rates trade CPU for input latency and LED refresh.

**Action:** test rapid encoder turns, simultaneous button/key use, short key taps, LED feedback and held-key release under maximum audio load. Every physical control needs an explicit function mapping and regression fixture.

### 6.5 MIDI path correctness

The FM-1 TRS jack is documented as MIDI IN; do not assume it is a bidirectional TRS MIDI port. USB-MIDI and BLE-MIDI have separate platform constraints. The wiki records a possible stale UART receive-count issue in some implementations, but notes that the report is host-model evidence rather than a hardware reproduction.

**Action:** test USB and TRS input separately, preserve source identity, test disconnect/reconnect, ensure Note Off and All Notes Off cannot be lost under output backpressure, and classify unverified UART concerns as open rather than established defects.

### 6.6 Recovery and data safety

The FM-1 has a small flash with boot, application, system/user data and device-specific records. Full flash backup is recommended before firmware work; backups must be labelled per physical unit, not trusted solely by an inferred unit ID. Crash records, boot counters, watchdog and safe mode are proven patterns in the Felucca family.

**Action:** each project needs an install/rollback checklist and exact package identity; never alter flash layout or loader assumptions without a separately reviewed migration and backup path.

## 7. Research decisions

1. **No universal HAL/Foundation implementation is required.** The previous compatibility audit is retained as a description of platform differences, not a mandate to unify them.
2. **The shared research value is in test methods, contracts and evidence discipline**, not in forcing common hardware code.
3. **h1 is the next highest-value source audit** for M55/FM Tune WebPlayer parity, renderer design, portable core, display transfer and deterministic multi-core tests.
4. **Optimist + LinuxSampler are the next highest-value source audits** for Roland sample-source scheduling and storage/streaming.
5. **Plaits is the next highest-value source audit** for M55 voice/module architecture and reusable DSP patterns.
6. **FM-1 community measurements are useful but not equivalent to our own hardware validation.** Tag every borrowed claim as upstream-documented, community-measured, source-inspected, host-tested, target-built or hardware-tested.

## 8. Next concrete investigation sequence

1. Inspect h1's `core/h1.h`, event queue, snapshot publication, note ownership, sample playback, host runner and CI; build a feature-by-feature adoption note for M55 and FM Tune.
2. Inspect Optimist's complete SD-card design and tests, then map its buffer/scheduling model onto Roland's external-host concept without assuming transport feasibility.
3. Inspect LinuxSampler's voice, disk-thread and stream-refill code to distinguish the essential algorithm from desktop-specific implementation.
4. Inspect Plaits' parameter interpolation, voice allocator, engine contract and tests; map only applicable pieces to M55.
5. Audit OG Synth's storage/update code and FM1 Open's SDK boundary for practices not already covered.
6. For each of the three product repositories, create a separate “adopt / adapt / reject / investigate” list. No product code changes until the relevant owner-approved acceptance gate is defined.

## 9. Evidence and limits

- **Source inspected:** h1 architecture/app/two-core tests/release checklist; Optimist SD design/stream implementation; Plaits voice and entry point; Dinghy API; FM-1 wiki; LinuxSampler architecture material.
- **Documented hardware evidence:** cited community reports/measurements (not reproduced on our own FM-1 here).
- **Not done:** no local firmware build, no physical-device measurement, no external sample transport prototype, no project-code change.
- **Licence note:** h1 MIT; Plaits MIT; Optimist GPL-3.0-only; Dinghy GPL-3.0-only; fm1-base/felucca-bsp MPL-2.0. Reuse must retain notices and check dependency/build combinations file by file.

## 10. References

### FM-1 firmware platforms and projects
- FM-1 Programming Guide: https://fm1-dev.github.io/wiki/Programming-Guide.html
- Choosing a Base: https://fm1-dev.github.io/wiki/Choosing-a-Base.html
- fm1-base as a Base: https://fm1-dev.github.io/wiki/FM1-Base.html
- Performance: https://fm1-dev.github.io/wiki/Performance.html
- Debugging: https://fm1-dev.github.io/wiki/Debugging.html
- Simulators and Emulators: https://fm1-dev.github.io/wiki/Simulators-and-Emulators.html
- Display: https://fm1-dev.github.io/wiki/Display.html
- Controls: https://fm1-dev.github.io/wiki/Controls.html
- MIDI and USB: https://fm1-dev.github.io/wiki/MIDI-and-USB.html
- Flash Storage: https://fm1-dev.github.io/wiki/Flash-Storage.html
- Recovery: https://fm1-dev.github.io/wiki/Recovery.html
- Known Projects: https://fm1-dev.github.io/wiki/Known-Projects.html
- Dinghy: https://github.com/zvenson/dinghy
- h1: https://github.com/jakehandy/h1
- Optimist: https://github.com/w0ts/optimist
- OG Synth: https://ogsynth.cc/
- M-VAVE FM1 Open: https://github.com/MVAVE-Official/Firmware

### DSP and sampler architecture
- Mutable Instruments Eurorack firmware: https://github.com/pichenettes/eurorack
- Plaits architecture: https://arachnegl.github.io/eurorack/plaits/ARCHITECTURE.html
- LinuxSampler architecture: https://linuxsampler.org/about.html
- LinuxSampler streaming design: https://sourceforge.net/p/linuxsampler/news/2002/10/diagram-streaming-samples-from-disk/
- Roland S-760 Supplemental Manual: https://www.sgroup.ca/archive/docs/S760_Supplemental_Manual.pdf
- Roland S-760 Owner's Manual: https://static.roland.com/assets/media/pdf/S-760_OM.pdf
