# Android BLE-MIDI peer — current handover / review brief

## Purpose and scope

Phone-only Phase A P3 test peer for `fm1-interop-specs`: Nubia Z2462N / Android 16 is the BLE-MIDI GATT peripheral; iPhone Bluefy is the Web Bluetooth central.

This is interop test tooling only. It is not an FM-1 implementation and does not authorize Phase B. Do not connect or flash FM-1 firmware as part of this test.

## Current review vehicle

- PR: [Draft PR #16](https://github.com/d5vnphr62h-lang/fm1-interop-specs/pull/16).
- Base: `consolidate/phase-a-measurement-metrics` at `1b9caac8e11e0ae92bcc13aae79ee121ac358b63`.
- Branch: `integration/pr13-plus-android-peer-2026-12-26`.
- Latest successful Android app/test build commit: `264306d07623f60bd801aa940b485d3e0480b5ba`; subsequent branch changes are handover documentation only.
- PR #16 remains Draft/open/unmerged. Do not merge without owner approval.
- Older PR #14 remains Draft/open and untouched; it is divergent and is no longer the preferred review vehicle.
- PR #13 remains Draft/open and is the Phase A measurement baseline.

## Target topology

1. Nubia Z2462N / Android 16: native Android app, BLE advertiser + GATT server.
2. iPhone: Bluefy opens the Phase A sender over HTTPS.
3. Bluefy connects to the BLE-MIDI service and sends v0.3 SysEx DATA frames.
4. Android reassembles frames, commits each complete message once, and sends ACK/NACK through BLE-MIDI notifications.

P3 only. This does not cover P1 (Android USB-MIDI) or P2 (Android Chrome BLE-MIDI).

## BLE-MIDI GATT identifiers

- Service: `03b80e5a-ede8-4b33-a751-6ce34ec4c700`
- Characteristic: `7772e5db-3868-4112-a1a9-f2669d106bf3`
- CCCD: `00002902-0000-1000-8000-00805f9b34fb`
- Characteristic properties: Read, Write, Write Without Response, Notify.

The advertisement includes the BLE-MIDI service UUID and intentionally omits the local device name to fit the legacy advertising payload limit. The app status label is **Advertising BLE-MIDI service**. A scan may show a generic device name or no friendly name; Bluefy's sender filters by service UUID.

## v0.3 protocol boundary

Use repository `SPEC.md` and `test-vectors/v0.3-vectors.json` as authority.

- Frame: `F0 7D 03 type msg_id seq total payload checksum F7`.
- DATA=1, ACK=2, NACK=3.
- Payload max 16 7-bit bytes per frame; assembled message max 2032 bytes.
- Stop-and-wait, one active transfer per connection.
- ACK only after complete message validation and commit.
- Completion cache: 8 entries, 30 seconds from first commit; retransmission re-ACKs without a second commit; changed content with the same cached msg_id receives NACK ID_CONFLICT.
- Cache clears on disconnect.
- Reassembly timeout, response timeout, retry count and backoff remain open pending measurements. Do not substitute the sender's 2000 ms response-timeout UI default for a receiver reassembly timeout.

## Exact-current-HEAD software evidence

Latest successful Android app/test build commit: `264306d07623f60bd801aa940b485d3e0480b5ba`. The later handover-only update at PR HEAD is being rechecked by CI; do not describe the app artifact below as built from that later documentation commit.

- Android PR workflow [51883352256](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51883352256): **SUCCESS** on the exact current HEAD.
- Android push workflow [51883347773](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51883347773): **SUCCESS** on the exact current HEAD.
- Both jobs completed Android JVM unit tests, debug APK assembly and artifact upload successfully.
- PR workflow artifact: `fm1-ble-midi-peer-debug-apk`, ID `17886772424`, ZIP size 846,087 bytes, ZIP SHA-256 `898c25c05222f6a6f7a234b6afc590b8fbdbc2e23345c4bbf092c6f949cd911a`.
- APK inside PR artifact: `app-debug.apk`, size 852,785 bytes, SHA-256 `423224fd7b512707c3fd0af5669ddc7e2124d70bc210736b4b1d7787000486d0`.
- Push workflow artifact: ID `17887055939`, ZIP size 846,088 bytes, ZIP SHA-256 `bd72b68f3070d99d70bee81f6682e8f7e7f8226347a62c1a52f377c75084c9f5`.
- APK inside push artifact: size 852,785 bytes, SHA-256 `aa5406581efa346de2aea451454b7f8acdcb3bcf61207b3184959adcf6ae918c`.
- Both downloaded ZIP files passed archive integrity checks. Their APKs have the same 14 internal entry names and identical uncompressed entry contents; the APK byte hashes differ because the archive packaging differs. Use the PR workflow artifact as the canonical physical-test bundle.
- Both artifacts expire 2027-01-09; download the PR workflow artifact from its Artifacts section.
- Android conformance runner executes V3-01..V3-19, V3-21 and V3-22. V3-20 remains deliberately excluded because SPEC v0.3 does not define a receiver reassembly timeout.
- The Android test resource contains all 22 v0.3 scenarios; 21 are executed and the unresolved timeout case is explicitly skipped.
- These results are software/CI evidence only, not physical BLE validation.

## P3 physical test

Follow `PHYSICAL_TEST_CHECKLIST_P3.md`.

1. Download artifact ID `17909844141` from [PR workflow 51942745285](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51942745285). Verify ZIP SHA-256 `1cccd27b9e9f1f49157178b87a99f95958361ed1a26fce32cab3654c68ab4fcd`.
2. Install the debug APK on Nubia Z2462N / Android 16 and grant Nearby Devices permissions.
3. Start the peripheral; the app should show **Advertising BLE-MIDI service**.
4. Open https://d5vnphr62h-lang.github.io/fm1-interop-specs/ in Bluefy on iPhone.
5. Select P3 and connect to the BLE-MIDI service UUID. The scan name may be generic or absent.
6. Single-frame test: payload bytes = 8, transfers = 1. Confirm one ACK and one Android commit.
7. Multi-frame test: payload bytes = 40, transfers = 1. Confirm one ACK after reassembly and one Android commit.
8. Save sender raw JSON logs and use Android **Copy diagnostics**. Repeat the basic tests at least three times if practical.
9. Disconnect/reconnect and send a fresh transfer from sequence zero.

The current sender automatically allocates a new msg_id and has no manual replay/conflict control. Physical duplicate-ID replay and cached-ID conflict tests therefore remain **not run** with the ordinary UI. The UI also has no deterministic pause-between-frames control; mark mid-transfer interruption **not run** if it cannot be reliably induced.

Do not infer negotiated ATT MTU or connection interval from app logs. Do not set timeout/retry values from a single observed transfer.

## Open validation

- No physical Nubia ↔ iPhone Bluefy test has yet been performed.
- No negotiated ATT MTU or connection-interval measurement is claimed.
- Reassembly timeout, response timeout, retry count and backoff remain open pending measurement.
- P1/P2 and physical FM-1 validation remain out of scope.
- A successful run validates only the tested iPhone Bluefy ↔ Nubia Android 16 P3 path and tested app/sender revisions; it does not validate production reliability or other device/browser combinations.

No merge, firmware flash, license change, or downstream-project code change is authorized by this handover.
