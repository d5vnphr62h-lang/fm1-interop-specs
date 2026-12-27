# FM1UNE WebPlayer MIDI adapter — source review

**Evidence class:** PROJECT-SOURCE / DOCUMENTED-ONLY  
**Reviewed repository:** `d5vnphr62h-lang/fm1une`, default branch `main`. **Exact source snapshot:** `796fe6083d746f2aca02d141c886bba8e4957194`.  
**Physical hardware status:** NOT VERIFIED.

## Sources reviewed

- `docs/MIDI_PROTOCOL.md`
- `web-player/app.js`
- `.github/workflows/ci.yml`
- `.github/workflows/fm1u-ci.yml`
- `Makefile`
- `firmware/README.md`
- `firmware/portable/fm1_firmware_runtime.c`
- `firmware/tests/test_fm1_firmware_runtime.c`

## Browser MIDI behavior established by source

| Area | Source behavior | Evidence boundary |
|---|---|---|
| Web MIDI access | Calls `navigator.requestMIDIAccess({sysex:false})`; reports unavailable API and permission failure in the UI. | Source review only; no browser/device test claimed |
| Input selection | Attaches the same handler to every enumerated input. | No chooser or per-port selection |
| Output selection | Selects the first enumerated output. | No explicit output chooser; selection order is browser-provided |
| Channel | Uses MIDI channel 1 (zero-based channel index 0); other input channels are ignored. | Prototype behavior |
| Note input | Note On with velocity > 0 selects/holds a target note; Note Off and Note On velocity 0 release it. | WebPlayer target-note control path, not audio input |
| Note output | On-screen keyboard sends Note On on pointer-down and paired Note Off on pointer-up/cancel. | WebPlayer-originated MIDI output |
| CC output | Sends the declared implemented parameter CCs on channel 1. | Project-specific prototype mapping |
| CC input | Recognized CCs update corresponding UI controls; bypass updates without echoing the incoming message. | No robust multi-source arbitration |
| Connection state | Re-enumerates inputs/outputs on `onstatechange`, detaches old input handlers and reattaches to all current inputs. | No explicit per-port lifecycle or stable selected-port ownership |
| SysEx | No SysEx handshake or implementation. | Future proposal only |

## CC mapping boundary

The project document calls this **proposal v0**. The browser source implements a subset, but the documentation also identifies controls that are metadata-only, outbound-only or proposal-only. In particular:

- CC 20–25 are implemented browser controls for root, scale, retune, flex, humanize and vibrato.
- CC 27 and 28 are sent by the prototype, but the protocol document labels them control metadata only, without corresponding audio gain stages.
- CC 29 is outbound-only in the documented prototype; inbound UI synchronization is not implemented.
- CC 26 and CC 30 are proposal-only in the protocol document.
- The app source additionally declares CC 30–37 for EQ and sequencer controls. This source/documentation divergence must be resolved before treating the document's table as a complete normative map.

Therefore the existing `fm1une.cc-map.proposed` mapping profile remains **PROPOSED** and its mapping array remains empty. No CC map is attributed to stock FM-1 firmware.

## Firmware adapter boundary

The portable firmware runtime and its test cover shared DSP/runtime behavior such as sequence advancement, note/tie/rest resolution, pitch guard, pitch ratio, dynamics and EQ. They do not implement USB-MIDI/BLE-MIDI port handling or a physical FM-1 MIDI control map.

The Makefile's `test` target explicitly builds and runs `firmware/tests/test_fm1_firmware_runtime.c`. The main CI workflow invokes `make clean test wasm`, so this firmware-runtime host test is in that CI path. It remains a host-buildable portable adapter test, not a vendor-target or hardware test.

## CI and test coverage

The primary `.github/workflows/ci.yml` workflow checks WebPlayer syntax, preset schema, native C/WASM build, sanitizer tests, WASM parity and selected WebPlayer behavior tests. The separate `fm1u-ci.yml` workflow overlaps with a narrower set of checks; neither workflow contains a dedicated MIDI adapter test file or browser Web MIDI integration test.

No dedicated automated tests for the WebPlayer MIDI input/output path were found in the reviewed tree. This row is therefore documented/source-reviewed, not EXISTING-CI.

## Non-claims and follow-up

This review does not establish:

- physical FM-1 USB-MIDI or BLE-MIDI connectivity;
- BLE-MIDI GATT, MTU, reconnect or timestamp behavior;
- actual stock FM-1 key, encoder or button messages;
- browser port enumeration order on a particular host;
- MIDI loopback or end-to-end GarageBand behavior;
- flashable firmware or vendor-target MIDI support.

Follow-up before promoting the profile:
1. reconcile the protocol table with the app's complete CC constant map;
2. add isolated Web MIDI adapter tests with fake input/output ports;
3. test selected-port lifecycle and multi-input behavior;
4. capture actual FM-1 messages for the exact firmware identity before assigning device-side mappings.
