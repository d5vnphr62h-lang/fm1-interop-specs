# Android BLE-MIDI peer — current review update

**Date:** 24 December 2026  
**Repository:** `d5vnphr62h-lang/fm1-interop-specs`  
**PR:** [#12 — Android BLE-MIDI GATT test peer](https://github.com/d5vnphr62h-lang/fm1-interop-specs/pull/12)  
**Branch:** `chatgpt/android-ble-midi-peer`  
**Current PR head:** `ef2768073738919672f340feb23da54f421520af` (documentation-only commits after the validated code head `3b1c9395b2ce8f3a497d54190f219f9ab6e637bf`)  
**State:** Open / Draft / Unmerged

## Current CI evidence

- [GitHub Actions run 51607183985](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51607183985): **SUCCESS**.
- The workflow runs `gradle --no-daemon :app:testDebugUnitTest :app:assembleDebug`.
- Android compile/build, JVM unit tests and APK upload all passed.
- Unit-test suite: **23 tests** — 15 v0.3 receiver-core tests and 8 BLE-MIDI SysEx packet-decoder tests.
- APK artifact: `fm1-ble-midi-peer-debug-apk`, ID `17776902098`, size 839,667 bytes.
- Artifact ZIP SHA-256: `d959b6d682ac2f027fdbce4a4478177f77ae1fafe9e882f21551b0973fa62244`.
- [Download artifact from the Actions run](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51606727683).

## BLE-MIDI packet review

The implementation was checked against BLE-MIDI 1.0 (MMA/AMEI RP-052), especially the packet format and multi-packet SysEx rules:

- Every BLE characteristic packet begins with a header byte; bit 7 is set and reserved bit 6 is clear.
- The first packet of a SysEx message carries a timestamp byte before F0.
- A SysEx continuation packet starts with the BLE header and raw SysEx data; it does **not** carry a timestamp byte.
- System Real-Time messages may interrupt SysEx and must have their own timestamp byte.
- The final F7 must be preceded by a timestamp byte.
- Characteristic values must fit within negotiated ATT MTU minus 3 bytes.

The existing PR #10 sender uses the expected SysEx pattern: timestamp + F0 at the start, header-only continuation packets, and timestamp + F7 at the end. Its JS round-trip fixture does cover split frames, but it does not prove Android interoperability. The Android receiver now has independent packet-level tests for these cases.

### Corrections made in PR #12

1. Added `BleMidiSysExPacketDecoder.kt`, a transport-only decoder for the SysEx path.
2. Enforced BLE header reserved-bit validation.
3. Removed timestamp bytes from the SysEx byte stream while preserving System Real-Time bytes for the common MIDI stream layer.
4. Consumed timestamp/status pairs atomically. This avoids treating a high-valued timestamp byte as a second timestamp when it precedes a real-time byte followed by another timestamp (including the upper timestamp range).
5. Corrected the SysEx stream handling in `MainActivity.kt`: real-time bytes are logged and excluded from SysEx payload; a non-real-time status other than F7 aborts the current SysEx; F0 restarts it.
6. Bounded the untrusted SysEx frame accumulator to the v0.3 maximum of 25 bytes, including F0/F7.
7. Added the BLE-MIDI characteristic READ property and an empty read response for the initial characteristic read.

### BLE packet decoder test coverage

File: `tools/android-peer/app/src/test/java/org/fm1interop/blepeer/BleMidiSysExPacketDecoderTest.kt`

- Single-packet SysEx with both timestamps stripped.
- Multi-packet continuation without an inserted timestamp.
- Timestamped System Real-Time byte inside SysEx.
- Continuation packet beginning with timestamped System Real-Time.
- Continuation packet beginning with raw SysEx data.
- Invalid reserved header bit and missing initial timestamp.
- High timestamp values around real-time and EOX, guarding against an ambiguous-byte parsing regression.
- A maximum 25-byte v0.3 frame split across two 20-byte ATT payloads (20-byte first packet, 9-byte continuation).

### Current implementation files

- [BLE-MIDI SysEx packet decoder](https://github.com/d5vnphr62h-lang/fm1-interop-specs/blob/3b1c9395b2ce8f3a497d54190f219f9ab6e637bf/tools/android-peer/app/src/main/java/org/fm1interop/blepeer/BleMidiSysExPacketDecoder.kt)
- [Android GATT peer and SysEx ingress](https://github.com/d5vnphr62h-lang/fm1-interop-specs/blob/d3fddd43c23f3c972cd7f50339efbff62664c886/tools/android-peer/app/src/main/java/org/fm1interop/blepeer/MainActivity.kt)
- [BLE-MIDI packet decoder tests](https://github.com/d5vnphr62h-lang/fm1-interop-specs/blob/d3fddd43c23f3c972cd7f50339efbff62664c886/tools/android-peer/app/src/test/java/org/fm1interop/blepeer/BleMidiSysExPacketDecoderTest.kt)
- [v0.3 receiver core](https://github.com/d5vnphr62h-lang/fm1-interop-specs/blob/d3fddd43c23f3c972cd7f50339efbff62664c886/tools/android-peer/app/src/main/java/org/fm1interop/blepeer/V03ReceiverCore.kt)
- [v0.3 receiver tests](https://github.com/d5vnphr62h-lang/fm1-interop-specs/blob/d3fddd43c23f3c972cd7f50339efbff62664c886/tools/android-peer/app/src/test/java/org/fm1interop/blepeer/V03ReceiverCoreTest.kt)

## Still open — do not claim hardware conformance

- No physical Nubia Android 16 ↔ iPhone Bluefy connection has been tested.
- No real negotiated MTU or connection-interval measurement has been captured.
- No physical confirmation that Bluefy sends the exact continuation/timestamp pattern assumed by the sender-side implementation.
- No timing reconstruction is implemented; timestamp bytes are transport framing and are removed before the v0.3 SysEx parser. This is acceptable for the current framed SysEx test path, but must not be generalized to arbitrary MIDI timing.
- Reassembly timeout, response timeout, retry count and backoff remain measurement-dependent and open.
- PR #10's sender and its BLE encoder remain a separate dependency; `tools/measure/**` was not modified.

## Scope and governance

- Android peer is test tooling only.
- No FM-1 firmware, product code, presets, or Phase B changes.
- No changes to `tools/measure/**`.
- PR #12 remains Draft and unmerged. Do not merge it independently of PR #10 and owner approval.

## Reference

The BLE-MIDI 1.0 packet format and SysEx continuation requirements are documented in the MMA specification, particularly §§7–8. The v0.3 frame protocol remains defined by the repository's `SPEC.md`; this BLE transport work does not change it.
