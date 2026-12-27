# Roland S-760 × FM-1 MIDI and key-routing source review

**Evidence class:** PROJECT-SOURCE with project-local host tests  
**Reviewed repository:** `d5vnphr62h-lang/rs760-for-fm1`, default branch `main`. **Exact source snapshot:** `04d502291ac5858332b512bccf198064a9c63f97`.  
**Physical hardware status:** NOT VERIFIED.

## Sources reviewed

- `firmware/fm1/s760_fm1_app.c`
- `firmware/common/s760_key_state.h`
- `tests/s760_app_key_test.c`
- `tests/s760_key_state_test.c`
- `tests/s760_midi_queue_target_probe.c`
- `tests/run_s760_pcm_tests.sh`
- `.github/workflows/s760-pcm-host-tests.yml`
- `.github/workflows/s760-pi32v2-compile-smoke.yml`

## Source-backed MIDI behavior

| Contract | Implementation / test behavior | Evidence boundary |
|---|---|---|
| Physical key to MIDI note | 27-key model; base note 53 (F3), plus octave shift, clamped to MIDI 0–127. | Project source and host test |
| Note On | Sends status `0x90 | channel`, note and velocity 100. | Mocked `midi_send` host test |
| Note Off | Sends status `0x80 | captured channel`, captured note and velocity 0. | Mocked `midi_send` host test |
| Route ownership | Captures note and channel at Note On; forced release uses that original route even after selected part/channel changes. | Host test |
| Repress / short tap | Retires old activation before retrigger; balances quick taps with Note On and Note Off. | Host test |
| Panic/backup stop | Forces release of every active key before backup stop. | Host test; not a voice-engine panic |
| MIDI input | Drains platform `midi_get` queue; Note On updates last received note/channel; Note Off is consumed without thru echo. | Mock queue host test |
| Queue servicing | LCD idle callback drains the shared queue only while this app owns a screen redraw. | Mock queue host test |
| Queue pressure | Host test models a 64-event queue, USB backpressure, TRS drop behavior, wraparound and producer refill during drain. | Deterministic mock model; not live USB hardware |
| Target queue probe | Compiles a model of the pinned Dinghy MIDI ring access idiom for PI32v2. | Compiler-lowering probe only; not atomicity or hardware proof |

## Firmware and platform boundary

The application uses platform functions supplied by the selected FM-1 base firmware, including `midi_get` and `midi_send`. The app source describes a Dinghy/Felucca-family integration contract. It is an application layer, not a complete firmware image or sampler engine.

The app does not declare a universal external controller CC map. It emits notes from the physical key model and consumes incoming MIDI notes for display feedback. Incoming Note Off is not echoed. No BLE-MIDI GATT implementation is present in the reviewed app file; USB/BLE support depends on the selected base firmware.

The target queue probe models the queue access idiom found in the pinned platform. It must not be interpreted as a complete concurrency proof or as physical transport validation.

## Existing automated test mapping

The project runner `tests/run_s760_pcm_tests.sh` compiles and executes:
- `tests/s760_key_state_test.c`;
- `tests/s760_app_key_test.c` (including note/channel capture, forced release, short tap, queue servicing and queue-pressure cases);
- the PCM, format, audio-command and sample-page suites;
- the sample-pack Python tests.

The host CI workflow `.github/workflows/s760-pcm-host-tests.yml` invokes this runner. The separate PI32v2 workflow compiles the target queue probe and the actual application against the pinned Dinghy platform source, then links an application ELF. These are build/compile/link checks, not execution on a physical FM-1.

## Non-claims

This review does not establish:
- physical key-to-MIDI behavior on a connected FM-1;
- USB-MIDI endpoint behavior or BLE-MIDI GATT/MTU/reconnect behavior;
- exact stock firmware identity or universal stock button/encoder mappings;
- real-time MIDI queue atomicity under hardware interrupt load;
- audible S-760 sample playback or end-to-end DAW interoperability.

Physical validation remains separate and must record exact board/firmware, host, transport and raw MIDI traces.
