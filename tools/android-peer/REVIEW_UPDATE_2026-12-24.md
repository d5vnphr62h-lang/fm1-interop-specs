# Android BLE-MIDI peer — current review update

**Date:** 25 December 2026  
**Repository:** `d5vnphr62h-lang/fm1-interop-specs`  
**PR:** [#12 — Android BLE-MIDI GATT test peer](https://github.com/d5vnphr62h-lang/fm1-interop-specs/pull/12)  
**Branch:** `chatgpt/android-ble-midi-peer`  
**Current PR head:** `45c09f6727c8db68f9de4d4169dbcbb86321c462`  
**Base:** PR #13 branch `consolidate/phase-a-measurement-metrics`, head `d3ff9fae6fa21f14a1c0cfbabed4a7ff3f9bc494`  
**State:** Open / Draft / Unmerged

## Current CI evidence

- Earlier run [51607183985](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51607183985) passed Android build, the previous 23 JVM tests and APK upload on source commit `3b1c9395b2ce8f3a497d54190f219f9ab6e637bf`.
- After that validated source commit, the Android response encoder was corrected to put a BLE-MIDI timestamp immediately before F7.
- Added three JVM encoder tests. Current suite: **26 tests** (15 receiver-core, 8 inbound packet-decoder, 3 outbound packet-encoder).
- New workflow runs for the current PR head: push run [51818575278](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51818575278) and pull-request run [51818580395](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51818580395). Both were in progress at the time of this update. Do not claim the new revision passed until they finish.

## BLE-MIDI response encoder correction

The prior Android notification encoder emitted a timestamp before F0 but not before the final F7. The PR #13 browser packetizer does place a timestamp before F7. The Android response path now uses `BleMidiSysExPacketEncoder`, which emits:

- BLE-MIDI header;
- timestamp + F0;
- SysEx body;
- timestamp + F7.

The helper is constrained to one short characteristic packet. The v0.3 ACK/NACK response frames fit within the conservative 20-byte characteristic payload. Three JVM tests cover exact timestamp placement, ACK/NACK sizing, and invalid/oversized messages.

## BLE-MIDI inbound decoder

The implementation strips packet headers/timestamps, preserves MIDI real-time bytes for the common stream layer, and recognizes SysEx continuation packets (header then data, with no timestamp). Tests cover:

- Single-packet SysEx and timestamp removal.
- Continuation packets without invented timestamps.
- Timestamped System Real-Time bytes inside SysEx.
- High timestamp values around real-time and EOX.
- Invalid reserved header bit and missing initial timestamp.
- A maximum 25-byte v0.3 frame split across two 20-byte ATT payloads.

## v0.3 receiver core

The transport-independent receiver implements the DATA path, ACK/NACK, one active transfer, sequence checks, duplicate handling, 8-entry / 30-second completion cache, commit rejection and disconnect reset. Reassembly timeout and sender retry/backoff values remain open pending physical measurements.

## Still open — do not claim hardware conformance

- No physical Nubia Android 16 ↔ iPhone Bluefy connection has been tested.
- No real negotiated MTU or connection-interval measurement has been captured.
- No physical confirmation that Bluefy sends the exact packet stream expected by the Android decoder.
- Reassembly timeout, response timeout, retry count and backoff remain measurement-dependent and open.
- PR #13 sender transport tests are deterministic software/mock tests, not physical BLE validation.

## Scope and governance

- Android peer is test tooling only.
- No FM-1 firmware, product code, presets or Phase B changes.
- PR #12 remains Draft and unmerged.
- PR #13 is the shared measurement-tool baseline; PR #10 is superseded and should not be merged independently.
- No physical hardware validation is claimed.
