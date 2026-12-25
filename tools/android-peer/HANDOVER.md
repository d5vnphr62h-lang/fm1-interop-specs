# Android BLE-MIDI peer — independent handover / review brief

## Purpose

Build and validate a phone-only Phase A peer for `fm1-interop-specs`. The owner has an iPhone and a Nubia Z2462N running Android 16, but no computer. The Android app must act as a BLE-MIDI GATT **peripheral** so the iPhone can connect from Bluefy (Web Bluetooth central).

This is test tooling only. It must not be used as an FM-1, must not modify firmware/product code, and does not authorize Phase B.

## Ownership and branch boundaries

- Current integration branch: `integration/android-ble-midi-peer-pr13-2026-12-25`.
- Current review vehicle: Draft PR #14, based directly on PR #13's branch `consolidate/phase-a-measurement-metrics`.
- PR #13 consolidates and supersedes the PR #10 measurement harness; the Android peer is an additive layer on top of that baseline.
- Historical PR #12 is retained for audit history only; its branch ancestry diverges from PR #13 and must not be merged as-is.
- Claude is not to edit `tools/android-peer/` in parallel. On return, Claude may independently review this branch/PR and report issues without overlapping commits until ownership is agreed.
- Do not merge PR #13 or #12 without the owner's explicit approval.
- PR #11 is a duplicate measurement harness; compare any unique useful changes before closing it. Do not merge it.

## Target topology

1. Nubia Z2462N / Android 16: native Android app, BLE advertiser + GATT server.
2. iPhone: Bluefy opens the sender page from PR #13 over HTTPS.
3. Bluefy connects to the BLE-MIDI service and sends v0.3 SysEx DATA frames.
4. Android reassembles frames, commits each complete message once, and sends ACK/NACK through BLE-MIDI notifications.

First target is P3 only. This does not cover P1 (Android USB-MIDI) or P2 (Android Chrome BLE-MIDI).

## BLE-MIDI GATT identifiers

- Service: `03b80e5a-ede8-4b33-a751-6ce34ec4c700`
- Characteristic: `7772e5db-3868-4112-a1a9-f2669d106bf3`
- CCCD: `00002902-0000-1000-8000-00805f9b34fb`
- Characteristic properties: Write, Write Without Response, Notify.

Review packet timestamp handling carefully. PR #13 contains the current sender-side BLE-MIDI packetizer. Its browser tests validate the packet structure, but physical Bluefy interoperability remains unverified. Keep sender-side and Android-side framing consistent; do not introduce a private protocol.

## v0.3 protocol requirements

Use the repository's `SPEC.md` and `test-vectors/v0.3-vectors.json` as authority.

- Frame: `F0 7D 03 type msg_id seq total payload checksum F7`.
- DATA=1, ACK=2, NACK=3.
- Payload max 16 7-bit bytes per frame; assembled message max 2032 bytes.
- Stop-and-wait, one active transfer per connection.
- ACK only after complete message validation and commit.
- NACK reason codes: 1 INVALID_FIELD, 2 SEQUENCE, 3 BUSY, 4 ID_CONFLICT, 5 TIMEOUT, 6 TOO_LARGE, 7 APP_REJECTED.
- Completion cache: 8 entries, 30 seconds from first commit; retransmission must re-ACK without a second commit; changed content with same cached msg_id must NACK ID_CONFLICT.
- Cache clears on disconnect.
- The full sender retry sequence, including backoff and lost ACKs, must remain inside 30 seconds. No definitive response timeout/retry/backoff values until physical measurements.

## Current implementation state

- Native Kotlin Android app with a start/stop UI.
- BLE advertiser and GATT server.
- GATT service and characteristic above.
- Basic BLE-MIDI packet decoding and SysEx reassembly.
- v0.3 DATA receiver, ACK/NACK, 8-entry / 30-second dedup cache.
- Root GitHub Actions workflow builds a debug APK and uploads an artifact.
- No physical Android/Bluefy validation yet. CI result must be checked before calling the APK build successful.

## Review checklist

1. Build correctness: Android Gradle Plugin / Gradle / JDK compatibility, manifest permissions, API 31+ runtime permissions.
2. Peripheral correctness: service registration completes before advertising; connect/disconnect and CCCD notification subscription work.
3. BLE-MIDI correctness: packet header/timestamp parsing, fragmented SysEx, end timestamp + F7, notification framing, MTU constraints.
4. v0.3 correctness: validation order, 7-bit/checksum/frame length, seq gaps, identical/conflicting duplicates, BUSY, NACK rejected-id slot, cache expiry/eviction, disconnect reset.
5. Tests: compare all repository v0.3 vectors against the Android implementation; V3-01..V3-19 and V3-21..V3-22 are now wired into the JVM conformance runner. V3-20 remains excluded until a timeout value is specified. The runner checks exact responses, successful commits and defined counter deltas.
6. Evidence: separate CI build success, protocol-vector test success, and physical Bluefy/Nubia success. Never conflate them.

## Known limitations / questions

- Canonical v0.3 vector conformance: 21 scenarios passed in the Android JVM runner; V3-20 is deliberately excluded because SPEC v0.3 does not define a timeout value. Exact-head CI run 51833390691 passed all 28 JVM tests, assembled the debug APK and uploaded artifact 17867441065.
- The Android peer has not been run on the Nubia.
- Bluefy connection and log export have not been verified.
- Current PR #13 BLE packetization needs a device-level check; adjust it only through a coordinated change.
- P1/P2 remain outside this first milestone.
