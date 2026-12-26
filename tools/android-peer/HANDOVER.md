# Android BLE-MIDI peer — current handover / review brief

## Purpose

Phone-only Phase A P3 test peer for `fm1-interop-specs`. Nubia Z2462N / Android 16 acts as a BLE-MIDI GATT peripheral; iPhone Bluefy acts as the Web Bluetooth central.

This is interop test tooling only. It is not an FM-1 implementation and does not authorize Phase B. Do not connect or flash FM-1 firmware as part of this test.

## Current review vehicle and branch

- Current PR: [Draft PR #16](https://github.com/d5vnphr62h-lang/fm1-interop-specs/pull/16).
- Base branch: `consolidate/phase-a-measurement-metrics`, current base SHA `1b9caac8e11e0ae92bcc13aae79ee121ac358b63`.
- Head branch: `integration/pr13-plus-android-peer-2026-12-26`, SHA before this documentation/label correction `3c527acef74e69492fa8a67c430d674fb02a568b`.
- PR #16 is Draft/open/unmerged. Do not merge without owner approval.
- Older PR #14 remains Draft/open and untouched; it is divergent and is no longer the preferred review vehicle.
- PR #13 remains Draft/open and is the Phase A measurement baseline.
- Claude may independently review and report findings, but avoid parallel edits to `tools/android-peer/` until ownership is coordinated.

## Target topology

1. Nubia Z2462N / Android 16: native Android app, BLE advertiser + GATT server.
2. iPhone: Bluefy opens the Phase A measurement sender over HTTPS.
3. Bluefy connects to the BLE-MIDI service and sends v0.3 SysEx DATA frames.
4. Android reassembles frames, commits each complete message once, and sends ACK/NACK through BLE-MIDI notifications.

First target is P3 only. This does not cover P1 (Android USB-MIDI) or P2 (Android Chrome BLE-MIDI).

## BLE-MIDI GATT identifiers

- Service: `03b80e5a-ede8-4b33-a751-6ce34ec4c700`
- Characteristic: `7772e5db-3868-4112-a1a9-f2669d106bf3`
- CCCD: `00002902-0000-1000-8000-00805f9b34fb`
- Characteristic properties: Read, Write, Write Without Response, Notify.

The peripheral advertisement includes the BLE-MIDI service UUID and intentionally omits the local device name to remain within the legacy advertising payload limit. The app status label is **Advertising BLE-MIDI service**; the older `FM1-BLE-PEER` text was only a UI label, not a guaranteed scan name. Bluefy's sender filters by service UUID, so the device name is not required.

## v0.3 protocol requirements

Use repository `SPEC.md` and `test-vectors/v0.3-vectors.json` as authority.

- Frame: `F0 7D 03 type msg_id seq total payload checksum F7`.
- DATA=1, ACK=2, NACK=3.
- Payload max 16 7-bit bytes per frame; assembled message max 2032 bytes.
- Stop-and-wait, one active transfer per connection.
- ACK only after complete message validation and commit.
- NACK reason codes: 1 INVALID_FIELD, 2 SEQUENCE, 3 BUSY, 4 ID_CONFLICT, 5 TIMEOUT, 6 TOO_LARGE, 7 APP_REJECTED.
- Completion cache: 8 entries, 30 seconds from first commit; retransmission re-ACKs without a second commit; changed content with same cached msg_id receives NACK ID_CONFLICT.
- Cache clears on disconnect.
- Reassembly timeout, response timeout, retry count and backoff remain open pending measurements. Do not substitute the sender's 2000 ms response-timeout UI default for a receiver reassembly timeout.

## Current software evidence

- Exact PR #16 head before this correction: `3c527acef74e69492fa8a67c430d674fb02a568b`.
- Android PR CI run [51876848820](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51876848820): SUCCESS; Android JVM tests, debug APK build and artifact upload all completed.
- Artifact ID: `17883758636`; SHA-256: `d939e1368ed7be187be8f113902f3dff0f1576853981ac228fc9ca0024ddc2ad`.
- Android conformance runner executes 21 of 22 v0.3 scenarios. V3-20 remains deliberately excluded because the spec does not define the receiver reassembly timeout.
- The Android test resource currently matches the repository's 22 v0.3 vector scenarios.
- These results are software/CI evidence only, not physical BLE validation.

## P3 physical test

Follow `PHYSICAL_TEST_CHECKLIST_P3.md`:

1. Record Android/iPhone/iOS/Bluefy versions and exact artifact identity.
2. Start the Android BLE-MIDI peripheral and grant Nearby Devices permissions.
3. Open the Phase A sender page in Bluefy and connect by the BLE-MIDI service UUID.
4. Test single-frame and multi-frame transfer.
5. Test duplicate retry and, if the sender supports a controlled fixture, cached message-ID conflict.
6. Disconnect during a partial transfer, reconnect, then send again from sequence zero.
7. Copy complete Android diagnostics and save sender JSON/CSV logs.

Record lost writes/notifications and repeat each group at least three times. Do not infer negotiated ATT MTU or connection interval from application logs.

## Scope of any successful result

A successful run validates only the tested iPhone Bluefy ↔ Nubia Android 16 P3 path and tested revisions. It does not validate Android Chrome, Android USB-MIDI/P1, iPhone native CoreMIDI, FM-1 hardware, firmware, other devices, or production reliability.

No merge, firmware flash, license change, or downstream-project code change is authorized by this handover.
