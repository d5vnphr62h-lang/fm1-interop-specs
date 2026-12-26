# Android BLE-MIDI peer — current handover / review brief

## Purpose

Phone-only Phase A P3 test peer for `fm1-interop-specs`. Nubia Z2462N / Android 16 acts as a BLE-MIDI GATT peripheral; iPhone Bluefy acts as the Web Bluetooth central.

This is interop test tooling only. It is not an FM-1 implementation and does not authorize Phase B. Do not connect or flash FM-1 firmware as part of this test.

## Current review vehicle and branch

- Current PR: [Draft PR #16](https://github.com/d5vnphr62h-lang/fm1-interop-specs/pull/16).
- Base branch: `consolidate/phase-a-measurement-metrics`, base SHA `1b9caac8e11e0ae92bcc13aae79ee121ac358b63`.
- Head branch: `integration/pr13-plus-android-peer-2026-12-26`.
- Current validated head before this handover refresh: `388030cf702e1198c9259d8e707252a3425513d8`.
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

The peripheral advertisement includes the BLE-MIDI service UUID and intentionally omits the local device name to remain within the legacy advertising payload limit. The app status label is **Advertising BLE-MIDI service**. A scan may show a generic device name or no friendly name; Bluefy's sender filters by service UUID, so the name is not required.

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

## Current software evidence — exact PR #16 head

- Head: `388030cf702e1198c9259d8e707252a3425513d8`.
- Android PR workflow [51880547373](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51880547373): **SUCCESS** on this exact head.
- Android push workflow [51880543478](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51880543478): **SUCCESS** on this exact head.
- Android JVM tests, debug APK assembly and artifact upload succeeded in both runs.
- Current PR artifact: `fm1-ble-midi-peer-debug-apk`, ID `17885901266`, size 846,089 bytes, SHA-256 `c0391109ba0dda822f386877bbd5b3fb8d3f237a6f69401537e5811478439a6f`.
- Artifact expires 2027-01-09 01:55:20Z. Download from the PR workflow run's **Artifacts** section.
- Android conformance runner executes V3-01..V3-19, V3-21 and V3-22. V3-20 remains deliberately excluded because SPEC v0.3 does not define a receiver reassembly timeout.
- The Android test resource matches the repository's 22 v0.3 scenarios.
- These results are software/CI evidence only, not physical BLE validation.

## P3 physical test

Follow `PHYSICAL_TEST_CHECKLIST_P3.md`.

1. Download the artifact from PR workflow run [51880547373](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51880547373); verify the artifact ID and SHA-256 above where the downloaded archive permits verification.
2. Install the debug APK on Nubia Z2462N / Android 16 and grant Nearby Devices permissions.
3. Start the peripheral; the app should show **Advertising BLE-MIDI service**.
4. Open the Phase A sender page in Bluefy over HTTPS: https://d5vnphr62h-lang.github.io/fm1-interop-specs/
5. Select P3 and connect to the BLE-MIDI service UUID. The scan name may be generic or absent.
6. Single-frame test: payload bytes = 8, transfers = 1. Confirm one ACK and one Android commit.
7. Multi-frame test: payload bytes = 40, transfers = 1. Confirm one ACK after reassembly and one Android commit.
8. Save sender raw JSON logs and use Android **Copy diagnostics**. Repeat the basic transfer tests at least three times if practical.
9. Disconnect/reconnect and send a fresh transfer from sequence zero.

The current sender automatically allocates a new msg_id and has no manual replay/conflict control. Therefore physical duplicate-ID replay and cached-ID conflict tests are **not run** with the ordinary UI. The UI also has no deterministic pause-between-frames control; mark mid-transfer interruption **not run** if it cannot be reliably induced.

Do not infer negotiated ATT MTU or connection interval from app logs. Do not set timeout/retry values from a single observed transfer.

## Open validation and scope

- No physical Nubia ↔ iPhone Bluefy test has yet been performed.
- No negotiated ATT MTU or connection-interval measurement is claimed.
- Reassembly timeout, response timeout, retry count and backoff remain open pending measurement.
- P1/P2 and physical FM-1 validation remain out of scope.
- A successful run validates only the tested iPhone Bluefy ↔ Nubia Android 16 P3 path and the tested app/sender revisions. It does not validate Android Chrome, Android USB-MIDI/P1, iPhone native CoreMIDI, FM-1 hardware, firmware, other devices, or production reliability.

No merge, firmware flash, license change, or downstream-project code change is authorized by this handover.
