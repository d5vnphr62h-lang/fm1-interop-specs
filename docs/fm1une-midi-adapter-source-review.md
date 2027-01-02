# FM1UNE WebPlayer and firmware MIDI adapter — source review

**Evidence class:** PROJECT-SOURCE, with separate exact-head PROJECT-CI records for unmerged candidates  
**Reviewed repository:** `d5vnphr62h-lang/fm1une`  
**Current main snapshot:** `5234384030888fe8ec7c127a6da5972d382341a0`  
**PR #68 candidate:** `25d2faf9fe559e96bfd7b63603d2392dc46b7227`  
**PR #70 candidate:** `780173316404025a96f24963f154a22ee6f7030d`  
**Physical hardware status:** NOT VERIFIED.

## 1. Current main behavior

The main-branch WebPlayer still uses the original browser Web MIDI path:
- requests `navigator.requestMIDIAccess({sysex:false})`;
- attaches the same handler to every enumerated input;
- automatically selects the first enumerated output;
- filters incoming control/note handling to channel 1 (zero-based index 0);
- sends on-screen keyboard Note On/Off and project-specific CC messages;
- refreshes ports on `onstatechange`, without a stable selected-port/no-failover contract.

The project CC map remains proposal v0. It is not a stock FM-1 mapping. The protocol document and app constants require reconciliation before a normative profile is published. The existing mapping profile therefore remains PROPOSED with an empty mapping array.

## 2. PR #68 — native iOS CoreMIDI host and WebPlayer adapter candidate

Exact head: `25d2faf9fe559e96bfd7b63603d2392dc46b7227`.

Source adds:
- Swift WKWebView/CoreMIDI host scaffold and strict message validator;
- JavaScript native bridge adapter and source-aware WebPlayer MIDI router;
- explicit host bootstrap and port lifecycle tests;
- test steps in the WebPlayer CI workflows and a macOS/iOS Simulator host workflow.

The native host injects a version-1 object API and uses CoreMIDI. The JavaScript adapter prefers that API, then falls back to Web MIDI. The router owns held notes by input port ID + channel + note, releases notes on input disconnect/replacement/disposal, scopes channel-mode messages, and suppresses only exact paired-port echoes.

The native host generates session-scoped endpoint IDs. It does not currently establish a paired `groupId`; therefore the WebPlayer can use the single-output fallback, but deliberately leaves output unselected when multiple outputs cannot be paired unambiguously. This is safer than guessing.

Exact-head workflow evidence:
- FM1U WebPlayer CI: PASS, run [53056835707](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53056835707).
- FM1U WebPlayer checks: PASS, run [53056835765](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53056835765).
- Native iOS Host: PASS, run [53056835725](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53056835725).
- CodeQL: PASS, run [53056835676](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53056835676).
- Isolated PI32v2 bring-up: PASS, run [53056835687](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53056835687); this is only the isolated probe, not full FM Tune firmware.

These are PR-head CI results, not current-main evidence and not physical iPhone/FM-1 acceptance.

## 3. PR #70 — consolidated native host plus portable firmware MIDI candidate

Exact head: `780173316404025a96f24963f154a22ee6f7030d`.

PR #70 includes the complete #68 native-host/WebPlayer file set, then adds:
- portable C MIDI byte-stream parser/router;
- running-status and interleaved realtime handling;
- bounded 64-event queue and overflow panic/resync;
- bit-packed note ownership for 3 logical source classes × 16 channels × 128 notes (768 bytes);
- portable runtime held-note identity by source class + channel + note;
- CC120/123 source/channel release;
- pitch-profile controls and native tests.

Exact-head workflow evidence:
- FM1U WebPlayer CI: PASS, run [53194767956](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53194767956).
- FM1U WebPlayer checks: PASS, run [53194767994](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53194767994).
- Native iOS Host: PASS, run [53194768000](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53194768000).
- CodeQL: PASS, run [53194768003](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53194768003).
- Isolated PI32v2 bring-up: PASS, run [53194767962](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53194767962); this remains probe-only.

### Firmware router limitations found in source review

1. The portable C router identifies sources as USB, BLE and LOCAL classes. It does not preserve a distinct physical endpoint/port ID. Two simultaneous USB MIDI endpoints therefore share the same firmware ownership namespace. The JavaScript router is finer-grained (port ID + channel + note). This is a parity/integration gap to resolve if multiple same-transport endpoints are supported.
2. `fm1_midi_router_release_source_channel()` clears the router's internal bitset. It does not itself enqueue a synthetic `ALL_NOTES_OFF` event for the firmware runtime. The disconnect adapter must explicitly deliver a matching source-wide runtime release event; current unit tests cover the router bitset and runtime event behavior separately, not one end-to-end disconnect path.
3. Queue overflow resets router ownership and enqueues a global panic event. The runtime has a separate held-note overflow resync counter. The caller must ensure both state owners receive the same panic/resync transition; this cross-component path should have an integration test.
4. The C router's queue/parser synchronization model is not a documented concurrent producer/consumer contract. Do not assume it is safe for callbacks on multiple contexts without a serialized owner or a proven lock-free queue.
5. The native CoreMIDI bridge and JS router have host tests, but no physical iPhone/CoreMIDI/FM-1 cable test is recorded.

These are source-level gaps/risks, not claims of a reproduced hardware malfunction. The exact-head test pass does not close them.

## 4. Integration topology

PR #70 contains all 25 files changed by PR #68 and adds 11 firmware/DSP/test/build changes. It is therefore a consolidated stacked candidate, not an independent feature branch.

Recommended review topology:
- Treat #70 as the candidate that supersedes the standalone #68 integration path, subject to owner review.
- Do not merge #68 and then merge #70 unchanged; that would duplicate the #68 changes in the history.
- Before integration, resolve the source-class versus endpoint-ID gap and add an end-to-end disconnect/overflow resync test.
- Rerun all exact-head workflows after any change.
- Keep both PRs unmerged until the owner selects the integration path.

## 5. Main-branch classification and non-claims

The current main snapshot still has no dedicated MIDI adapter tests or native CoreMIDI host. Keep `FM1UNE-MIDI-001` classified as DOCUMENTED-ONLY for main. Record #68/#70 as separate Draft candidate evidence; do not promote the main row or mapping profile to implemented.

This review does not establish:
- physical FM-1 USB-MIDI/BLE-MIDI connectivity;
- BLE-MIDI GATT, MTU, timestamp or reconnect behavior;
- exact stock FM-1 key, encoder or button messages;
- physical iPhone/CoreMIDI/FM-1 compatibility;
- full FM Tune target firmware, audio DMA or DSP real-time performance;
- stock firmware CC mappings or a verified device-side port pairing.



## 4. PR #77 — consolidated candidate with disconnect/resync follow-up

Exact head at review: `d6187db9481a4584629780b17a5e237f03459dbb`. PR #77 is retargeted to `main` and consolidates the #68/#70 stack with additional router/runtime lifecycle fixes.

New portable C API `fm1_midi_router_disconnect_source()` resets the disconnected source's partial parser state, clears that source's router ownership and enqueues a source-wide `ALL_NOTES_OFF` event for the firmware runtime. The header now states that router operations are single-owner/single-thread confined; no lock-free or ISR-safe behavior is claimed.

New native tests connect the router queue to `fm1_fw_runtime_apply_midi_event()` and cover source-specific disconnect release, partial parser reset, and global queue-overflow panic propagation. Exact-head host validation for PR #77 passed: FM1U WebPlayer CI run [53229692669](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53229692669), FM1U WebPlayer checks run [53229692690](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53229692690), CodeQL run [53229692678](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53229692678), and isolated PI32v2 probe run [53229692654](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53229692654). The Native iOS Host Swift/simulator workflow [53229692807](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53229692807) remained queued at the check. The passing host suite includes the new C router-to-runtime disconnect, parser reset and overflow panic tests. The earlier #68/#70 workflow evidence remains tied to those exact older heads.

The candidate still does not resolve the USB/BLE/LOCAL source-class versus physical endpoint-ID distinction. It does not claim physical FM-1 MIDI, full target firmware, or hardware acceptance.

## 5. Follow-up

1. Resolve PR #68/#70 integration topology; #70 is the consolidated candidate.
2. Decide whether firmware source identity needs a stable endpoint token beyond USB/BLE/LOCAL class.
3. Add end-to-end tests that connect router ownership, disconnect cleanup, runtime held-note release and overflow panic.
4. Define and test the queue's producer/consumer ownership before target callbacks are connected.
5. Reconcile project CC constants and the parameter registry independently of the transport bridge.
6. Capture physical MIDI traces only after an exact firmware identity and a safe test setup are available.
