# FM-1 firmware engineering research for cross-project use

**Research date:** 2026-12-27  
**Repository role:** cross-project engineering notes; not a firmware specification  
**Status:** Research findings and recommendations — not implementation approval, not hardware certification

This note consolidates reusable findings from public FM-1 firmware projects, the FM-1 developer documentation, and the M55 firmware candidate audit. It exists so the three product projects can reuse relevant engineering evidence without treating each other's implementation details as shared requirements.

## 1. Executive findings

1. Four-voice polyphony and stereo processing are demonstrated design goals in the FM-1 community. Prysm documents four voices, two parts sharing those voices, panning, stereo chorus/delay/reverb and USB audio. L/RRY documents a stereo signal path and a load-management strategy. These are architectural precedents, **not proof that another firmware's limits or implementation can be copied into M55, FM Tune or Roland**.
2. Real-time acceptance must be based on the worst audio block and DMA lateness, not host throughput or average CPU load. Block duration depends on the selected platform base: fm1-base commonly uses 256 frames (~5.8 ms at 44.1 kHz); Felucca 1.0 and FM1 Open use 128 frames (~2.9 ms). Confirm the exact pinned runtime and callback contract for each project.
3. SRAM placement can improve worst-case audio timing, but only measured hot functions and their call graph should be moved. Inspect linker maps/disassembly and ensure all callees/data are safe in the relevant execution context.
4. A single-core design is the safer baseline. CPU2 can increase headroom, but it introduces shared-memory, synchronization, job ownership, worker-failure and fallback obligations. A single-core fallback must remain valid.
5. Stereo FX do not require blindly duplicating every large mono delay/reverb buffer. Community projects demonstrate lower-rate effect processing, compact stereo returns, shared coefficients with per-channel histories, lazy allocation and bounded effect-memory strategies.
6. Cross-project transfer should be selective: reusable measurement and memory/concurrency principles belong here; project-specific MIDI semantics, DSP contracts, storage formats, UI mappings and product tests remain in their own repositories.

## 2. FM-1 timing and execution constraints

### Audio deadlines

The FM-1 audio renderer runs against a DMA half-buffer deadline. The relevant budget is the duration of one half, not the total audio buffer or an average over many callbacks.

| Platform family / example | Typical half-buffer | Approximate deadline at 44.1 kHz |
|---|---:|---:|
| Felucca 1.0 family | 128 frames | 2.90 ms |
| M-VAVE FM1 Open | 128 frames | 2.90 ms |
| fm1-base / Dinghy | 256 frames | 5.80 ms |

These are documented family defaults, not a universal hardware constant. Verify the pinned platform headers, actual sample rate, callback quantum and DMA behavior for the target candidate.

Required telemetry for a credible real-time claim:
- maximum render duration per block and a rolling peak window;
- elapsed-deadline violations, DMA half-buffer lateness and underrun/dropout counters as separate metrics;
- average load for trend visibility, never as a substitute for peak timing;
- voice count including release tails, retrigger overlap and voice stealing;
- active FX, modulation, MIDI/control traffic and UI activity during the same run;
- target clock and sample rate.

Host benchmarks are useful for deterministic regression and relative comparisons. They do not establish PI32v2 timing or hardware deadline compliance.

### Hot-path rules

The FM-1 developer guidance and community projects support these review rules:
- use single-precision float only where the selected toolchain/runtime supports the hardware FPU; avoid accidental double promotion and inspect linked helper routines;
- inspect the exact compiler flags and map/disassembly rather than assuming every AC791N firmware uses the same FPU model;
- precompute coefficients and expensive control-rate values when their inputs change;
- avoid divisions and transcendental functions in inner sample loops where an equivalent bounded/cacheable approach is valid;
- keep flash operations and blocking work out of audio interrupt/callback paths;
- spread large preset/control updates across blocks when musically acceptable;
- flush or bound tiny feedback states if target measurements show subnormal handling is costly;
- measure with the busiest UI and input activity, not only a silent screen.

Do not apply integer-only or fixed-point advice from one firmware as a blanket rule to an FPU-enabled build. The correct contract is the actual pinned toolchain and linked runtime.

### SRAM placement

The FM-1 wiki reports material peak-time improvements in some workloads after moving hot code from flash/XIP to SRAM. This is a technique to measure, not a guaranteed speedup.

For any product candidate:
1. identify the hottest DSP routines from target profiling;
2. inspect the linker map and disassembly to confirm their actual section placement;
3. account for called functions, lookup tables and constants needed during flash-busy periods;
4. verify RAM-code capacity, stack and data/pool headroom;
5. compare maximum block time before and after on the same hardware, patch, clock, sample rate and workload.

Do not move whole modules into scarce SRAM without a profile and memory budget.

## 3. Community firmware precedents

### Prysm — four voices, parts and stereo FX

Repository: https://github.com/NicholasPratt/Prysm

The project documentation describes:
- four polyphonic voices shared between one or two parts (SINGLE, DUAL, SPLIT, LAYER);
- two oscillators per voice, separate part pan and per-part effect sends in DUAL mode;
- stereo chorus, delay and plate reverb, with routing and USB audio;
- integer/fixed-point synthesis and effect state on the FM-1.

Its source documents an audio-ISR renderer reading precomputed/RAM-resident state, while the main loop prepares patches and tables. This is a useful reference for voice sharing, separation of control preparation from audio rendering, and stereo routing. Its fixed-point arithmetic and four-voice contract are not directly comparable to a floating-point M55 engine.

### L/RRY — stereo and overload handling

Repository: https://github.com/oscillr/LRRY

The reviewed source shows:
- stereo interleaved DMA output and per-half timing;
- maximum audio time, late-half and deadline accounting;
- explicit overload detection and a staged voice-shedding response;
- SRAM-specific linker sections for selected hot/audio code.

This is evidence that overload handling can be made explicit and observable. Emergency shedding is a musical behavior change and should never be silently introduced as a default. Any adoption requires documented priorities, counters, release-tail behavior and a user-visible policy. Its multi-core assumptions are not a drop-in concurrency model for other projects.

### Melodee — measurement, workload admission and compact stereo effects

Repository: https://github.com/keremimo/melodee

The project provides a particularly useful measurement pattern:
- per-stage and complete interrupt timing;
- peak and deadline accounting;
- explicit separation of normal capacity stealing from emergency CPU shedding;
- workload/admission budgets based on simultaneous active voices and tracks, not merely held keys;
- dynamic/lazy FX memory allocation and effect-rate options.

Its documentation records one specific device run sustaining five Prophet voices with bidirectional USB audio and shared chorus, with a reported 2,141 µs complete-interrupt upper bound against a documented ~2,901 µs half-buffer deadline. This is a **single workload result for that firmware build and device**, not a universal FM-1 capacity figure or a guarantee for other engines.

The reviewed stereo reverb implementation has a mono input and stereo return and statically asserts a tank structure below 20 KiB. This is a useful memory-efficiency precedent, not a claim that its sound or algorithm is equivalent to another project's reverb.

### FM-1 platform guidance and other projects

- FM-1 Developers' Wiki — Programming Guide: https://fm1-dev.github.io/wiki/Programming-Guide.html
- Performance: https://fm1-dev.github.io/wiki/Performance.html
- Audio Output: https://fm1-dev.github.io/wiki/Audio-Output.html
- Second Core: https://fm1-dev.github.io/wiki/Second-Core.html
- Known Projects: https://fm1-dev.github.io/wiki/Known-Projects.html
- JIANT: https://github.com/juanjiant-bit/JIANT
- Ravel FM-1: https://github.com/De-Pattern/Ravel_FM1
- fm1-base: https://github.com/charlesvestal/fm1-base

The wiki documents that base families differ in audio block size and execution structure. Treat each firmware's platform adapter as authoritative for that product. JIANT and Ravel are useful comparative references; no M55-specific performance claim is inferred from them in this note.

## 4. M55 candidate audit — exact evidence boundary

### Source identity

- Product repository: https://github.com/d5vnphr62h-lang/moog55
- Source baseline audited: `373528928e3bdb6e2ca0eb0918e711fe61a0dc7f`
- Documentation-only candidate branch at time of note: `claude/m55-fw-candidate-2026-12-27`
- Candidate PR: https://github.com/d5vnphr62h-lang/moog55/pull/150
- Documentation HEAD at time of note: `c8ba607818dc3a684097283626dd0fc5761bc087`

No source changes were made as part of this research.

### Existing M55 implementation observations

- The FM-1 app calls `m55_engine_render_stereo_f32()` and writes separate left/right output samples.
- The DSP renderer has a stereo dry path. In poly mode, pan is derived from active note pitch; mono mode is centred.
- The stereo side is bounded against the centred mono/FX output to preserve headroom and the intended mono fold-down.
- The firmware preset loader deliberately forces `poly_mode = false` pending PI32v2 worst-case timing evidence. The engine can represent up to eight voices, but that is not the active firmware preset contract.
- The existing delay and reverb returns are mono-centred. The current drive stage also operates on the shared mono signal.
- Existing native C regression tests cover stereo pitch spread, nonzero side information, mono fold-down tolerance and centred mono mode. Edge coverage can still be expanded (clipping extremes, release/voice-steal transitions, long maximum-load runs).
- The current eight-voice host FX benchmark calls the mono render API. It is not a stereo-render benchmark and is not target timing evidence.

### Static target memory evidence

Target package run #212:
https://github.com/d5vnphr62h-lang/moog55/actions/runs/52026448833

Exact source commit: `373528928e3bdb6e2ca0eb0918e711fe61a0dc7f`.

Reported static figures:
- RAM code: 3,752 B / 32,768 B;
- `.data + .bss`: 40,204 B / 98,304 B;
- pool: 227,672 B / 344,064 B;
- free pool: 116,392 B.

The target build job succeeded and produced a development package. The separate static package/recovery audit job was cancelled; therefore the overall workflow was not a full successful audit. Static linker figures do not establish runtime stack high-water or audio performance.

The current maximum delay ring is 57,601 16-bit samples (115,202 B). A second equally sized delay ring would consume nearly all reported free pool before overhead. The current reverb delay-line storage is approximately 7,489 float samples (~29,956 B); simply duplicating the full reverb state as well would exceed the free pool. This is a static capacity calculation, not a runtime allocator measurement.

### M55 recommendations — not yet implemented

1. Preserve the current stereo dry renderer and mono fold-down regression contract.
2. Add an explicit configurable voice limit (at least 1/2/4/8) for controlled target profiling; do not infer a four-voice mode from the current mono/eight-voice boolean.
3. Add a dedicated stereo target/host benchmark using `m55_engine_render_stereo_f32()`, with the same workload matrix as mono.
4. Instrument maximum per-block render duration, DMA lateness, deadline misses and underruns on the actual PI32v2 target.
5. Profile the current hot path. Candidates include per-sample pitch conversion/transcendentals and per-block reverb coefficient recomputation; optimize only after target measurements and numerical regression tests.
6. Avoid unconditional duplicate full-length stereo delay/reverb buffers. Evaluate compact stereo reverb, lower-rate stereo delay, ping-pong or cross-coupled designs, and shared coefficient/per-channel state approaches with explicit RAM and CPU budgets.
7. Keep CPU2 disabled until a separately reviewed job/ownership/synchronization model exists and the single-core fallback is proven.
8. Treat four-voice stereo as a development target, two voices as a possible fallback profile, and neither as hardware-certified until the target acceptance matrix passes.

## 5. Cross-project applicability matrix

| Project | Reusable findings | Keep project-specific |
|---|---|---|
| Moog Modeler 55 | DMA peak timing, SRAM hot-path profiling, stereo benchmark design, compact FX memory strategies, explicit voice admission, single-core-first concurrency | M55 oscillator/filter DSP, patch format, Moog panel mapping, StateSync/RemoteFM1 semantics, M55-specific voice/FX acceptance |
| FM Tune / FM1UNE | Real-time peak timing, block-size verification, hot-path profiling, SPSC ownership discipline, single-core-first policy, transport/UI work kept out of audio callback | Pitch tracker, input/monitor/output buses, calibration and latency contracts, DAW/MIDI mapping, audio ingress and FM Tune acceptance |
| Roland S-760 × FM-1 | DMA timing and memory-budget discipline, SRAM placement method, bounded audio work, single-core baseline, explicit ownership and target profiling | Sampler voice model, sample streaming/cache policy, sample-rate conversion, ZIP/WAV validation, Roland hierarchy and S7 transfer semantics |

Applicability means “review this as a relevant engineering prompt”, not “copy the implementation” or “the target has been validated”.

## 6. Reusable target acceptance template

Each product should record its own target-specific values and fixtures. Suggested common fields:

- exact repository, branch and source commit;
- exact platform/base commit, toolchain and compiler flags;
- FM-1 hardware/chip variant and clock;
- sample rate, block/half-buffer frames and resulting deadline;
- workload: voices including release tails, active effects, modulation, MIDI/control traffic, UI activity;
- maximum block time, average time, deadline misses, late DMA halves and underruns;
- SRAM code/data/pool usage and runtime stack high-water if measurable;
- output checks: finite samples, clipping/headroom, mono fold-down where stereo applies;
- test repetitions, duration, raw logs and any emergency voice shedding;
- explicit evidence label: host-only, target-build-only, target-measured, or physically validated.

Do not copy timing numbers between projects, hardware units, clocks, platform bases or block sizes.

## 7. Evidence and status labels

Use these labels consistently:
- **Source-observed:** directly visible in a pinned source revision or documentation.
- **Host-tested:** test/benchmark ran on a host; not device timing.
- **Target-build:** compiled/linked/package generated for the target; not runtime validation.
- **Target-measured:** instrumented on a physical target with reproducible workload and logs.
- **Hardware-validated:** full acceptance procedure completed on the relevant physical FM-1, including behavior and recovery where applicable.
- **Proposal:** recommendation only; not implemented or owner-approved.

At the date of this note, the M55 stereo architecture is source-observed and target-build tested, but not PI32v2 timing-measured or physically stereo-validated. Prysm/L/RRY/Melodee features are source/documentation observations; their claims must be checked against the exact upstream revisions before using them as requirements.

## 8. Sources

- FM-1 Developers' Wiki Programming Guide: https://fm1-dev.github.io/wiki/Programming-Guide.html
- FM-1 Developers' Wiki Performance: https://fm1-dev.github.io/wiki/Performance.html
- FM-1 Developers' Wiki Audio Output: https://fm1-dev.github.io/wiki/Audio-Output.html
- FM-1 Developers' Wiki Second Core: https://fm1-dev.github.io/wiki/Second-Core.html
- Prysm repository: https://github.com/NicholasPratt/Prysm
- L/RRY repository: https://github.com/oscillr/LRRY
- Melodee repository: https://github.com/keremimo/melodee
- JIANT repository: https://github.com/juanjiant-bit/JIANT
- Ravel FM-1 repository: https://github.com/De-Pattern/Ravel_FM1
- fm1-base repository: https://github.com/charlesvestal/fm1-base
- M55 source baseline: https://github.com/d5vnphr62h-lang/moog55/tree/373528928e3bdb6e2ca0eb0918e711fe61a0dc7f
- M55 target package run #212: https://github.com/d5vnphr62h-lang/moog55/actions/runs/52026448833

This document intentionally does not alter `SPEC.md`, the v0.3 wire protocol, any schema or test vector. It is engineering research, not a new protocol requirement.


## 9. Downstream FM-1 platform observations added by the Moog55 audit (2026-12-28)

This section indexes two downstream observations because they may inform all three FM-1 product projects. They are leads and test inputs, not shared capability guarantees.

### 9.1 BLE-MIDI GATT observation recorded in Moog55

Moog55 Draft PR #114 records an Android/nRF Connect observation of an FM-1 advertising the standard BLE-MIDI service UUID `03b80e5a-ede8-4b33-a751-6ce34ec4c700` and MIDI characteristic UUID `7772e5db-3868-4112-a1a9-f2669d106bf3`. A captured notification sequence was decoded as Note On and matching Note Off for the same channel and note, with receiver-log timestamps 2.879 seconds apart.

Evidence boundary:
- This is a downstream recorded observation, not an independently repeated Interspecs test.
- The raw capture is represented in the Moog PR #114 note; the Interspecs repository does not contain the original capture artifact.
- BLE-MIDI packet timestamp/framing semantics, multi-key behavior, reconnect behavior, negotiated PHY and latency remain unverified.
- A characteristic exposing WRITE properties does not prove successful host-to-FM-1 MIDI control.
- The observation does not establish USB-MIDI, USB Audio Class, Bluetooth A2DP or audio transport behavior.

Cross-project use:
- FM1UNE, Moog55 and Roland may use this as a concrete candidate FM-1 BLE-MIDI discovery/decoder fixture, but each adapter must independently test packet parsing, Note On/Off, overlapping notes, disconnect/reconnect and source ownership.
- Preserve transport source identity and channel through normalization. Do not treat a matching note number across USB/BLE as proof of one duplicated logical event.
- Keep physical capture evidence separate from Android peer builds and synthetic host vectors.

Source: Moog55 [Draft PR #114 — FM-1 BLE platform findings](https://github.com/d5vnphr62h-lang/moog55/pull/114).

### 9.2 USB audio capability lead recorded in Moog55

Moog55 Draft PR #135 notes that the separate STRANGER SYNTH FM-1 project declares `usb-audio-in` and `usb-audio-out` in its published firmware manifest. A user observation of iPhone WhatsApp voice-message audio being heard through an FM-1 was also recorded, but the transport was not identified.

Evidence boundary:
- The STRANGER SYNTH manifest is evidence about that separate firmware project only.
- The WhatsApp observation does not identify whether audio used USB Audio Class, Bluetooth A2DP or another route.
- Neither observation proves that Felucca, fm1-base, the M-VAVE SDK, Moog55, FM1UNE or Roland exposes USB audio.
- USB audio must remain distinct from USB-MIDI, BLE-MIDI and Bluetooth media audio.

Before any project adopts USB audio, inspect its exact platform descriptors and role (USB host/device), sample format/rate/channel count, endpoint and buffer ownership, callback/deadline contract, and simultaneous MIDI behavior. Run project-specific target build and hardware tests; do not infer support from another firmware manifest.

Source: Moog55 [Draft PR #135 — Roland audit applicability and FM-1 platform leads](https://github.com/d5vnphr62h-lang/moog55/pull/135); [STRANGER SYNTH manifest](https://github.com/swtdr34mz-afk/STRANGER_SYNTH/blob/main/firmware.json).

### 9.3 PI32v2 portability findings must remain project-scoped

The Roland S-760 audit's `__divdi3` unresolved-helper finding is a useful prompt for other projects to inspect their own exact target ELF and toolchain output. It is not evidence that Moog55 or FM1UNE contains the same helper. Each project must run its own compile/link and symbol audit against its pinned platform base, compiler and exact source SHA. Likewise, a successful PI32v2 compile in one project does not establish another project's target compatibility.

This is consistent with the existing rule that shared platform findings are review prompts; DSP, transport and product acceptance remain owned by each downstream repository.


### 9.4 MIDI event identity is distinct from source ownership

Moog55 Draft PR #158 documents a useful cross-project distinction between:
1. **Source identity** — transport endpoint plus MIDI channel, used for ownership and disconnect cleanup.
2. **Logical event identity** — the originating event, independent of how many transports carry copies.
3. **Transport delivery identity** — one delivery attempt on one link, useful for diagnostics and retry accounting.

This distinction is relevant to FM1UNE, Moog55 and Roland because all three have MIDI routing or ownership concerns, but it is a design principle rather than an approved shared wire protocol.

A source ID must not be used as a logical event ID. Two independent sources may legitimately send the same pitch/value close together. Conversely, one event mirrored by a bridge may arrive on two transports. MIDI 1.0 messages do not carry a general origin token or sequence, so a receiver cannot safely infer that two same-pitch events are duplicates from pitch, timestamp proximity or payload hash alone.

Cross-project guidance:
- Keep per-source note ownership and per-event echo suppression as separate mechanisms.
- If a bridge needs cross-transport duplicate suppression, define how origin/session and sequence metadata are preserved, bounded cache expiry and wrap/session rollover, and payload consistency checks.
- Without correlation metadata, preserve independent events and report the limitation; do not introduce a heuristic time-window deduplicator.
- Each project must test its own route lifecycle, Note On/Off pairing, disconnect cleanup and any bridge-specific correlation behavior. No common runtime or shared MIDI mapping is implied.

Source: Moog55 [Draft PR #158 — MIDI event identity and state reconciliation design](https://github.com/d5vnphr62h-lang/moog55/pull/158). The source is a Moog-specific design review; this section extracts only the reusable identity distinction and does not promote the proposal to an approved Interspecs protocol.


### 9.5 CC120 / CC123 separation — FM1UNE Android controller observation

A prior FM1UNE Android test used an Arturia MiniLab as a MIDI input on Nubia Android/Chrome. The piano keys delivered notes; Pad 1 was assigned CC120 and Pad 2 CC123. The user observed that the WebPlayer stopped sounding when both controls were used while a note was held. The controller knobs did not change M55 parameters in that setup.

Evidence boundary:
- This is an owner-observed integration note, not a raw MIDI capture or a formal acceptance test.
- The combined Pad 1 + Pad 2 observation does not isolate the individual effect or ordering of CC120 and CC123.
- It does not establish a defect in the Arturia, Android stack, FM1UNE, Moog55 or Roland.
- No physical FM-1 validation is implied.

Cross-project test gap:
- Keep CC120 (All Sound Off) distinct from CC123 (All Notes Off); do not implement them as interchangeable aliases.
- Test each controller independently and in sequence while a note is held. Interspecs PR #18 currently mentions CC123 as best-effort route-shutdown recovery in `docs/standard-midi-host-compatibility.md`, but its added vectors do not define CC120 behavior or source/channel-scoped CC120/CC123 ownership.
- Verify source + channel isolation when two independent transports own the same pitch.
- Verify the audible distinction between immediate sound suppression and normal note-release behavior, and ensure the final state cannot leave a stuck note.
- Record raw status/data bytes, source transport, channel, ordering, envelope state and audio result.

This is a shared MIDI interoperability test consideration for FM1UNE, Moog55 and Roland. Each product must define its own supported behavior and implement it in its own repository; this note does not add a protocol requirement or authorize a code change.


### 9.6 Event queue, note ownership and RESYNC boundaries — Moog55 source audit

Moog55's current native firmware source audit provides a concrete example of several reusable interoperability concerns:

- Distinguish source/owner identity, logical MIDI event identity and transport-delivery identity. They are not interchangeable.
- Keep source-scoped Note On/Off ownership separate from cross-transport event echo/deduplication.
- Protect critical release events from non-critical queue traffic with bounded admission policy.
- Define explicit behavior when even the critical release path is full: stale ownership, queued events and active gates must converge through a documented panic/RESYNC boundary.
- Keep producer/consumer topology explicit. An SPSC queue is only valid for its declared single-producer/single-consumer topology; a second producer or second core requires a new synchronization design.
- On reconnect or panic recovery, clear stale ownership before accepting new events, then restore state through a bounded, authority-defined snapshot.

**Do not copy Moog's numeric implementation as a shared requirement.** Its 128-slot ring (127 usable positions) and 16-entry critical Note Off reserve are Moog-specific design values. FM1UNE and Roland must independently select queue capacity, reserve policy, recovery semantics and producer topology based on their own runtime and target constraints.

Moog source audit and implementation evidence:
- [Moog55 reconciliation note, PR #164](https://github.com/d5vnphr62h-lang/moog55/pull/164)
- [Moog55 952 mono retrigger implementation, PR #165](https://github.com/d5vnphr62h-lang/moog55/pull/165)

For FM1UNE, apply this as a review prompt to its transport ingress, note-owner cleanup, disconnect handling and state-resync design; do not import Moog's 952 control or pitch-only event. For Roland S-760, review MIDI note ownership and any queue/consumer boundary separately from its sample-page request queue. The PI32v2 SPSC finding is a platform-specific warning, not proof that either other project's queue is incorrectly synchronized.

This is reusable design guidance only, not a new shared wire protocol or mandatory implementation contract.
