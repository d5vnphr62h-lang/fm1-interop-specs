# Android BLE-MIDI peer (Phase A)

This is a test-only Android BLE-MIDI GATT peripheral for the phone-only Phase A setup.

- Peripheral: Nubia Z2462N / Android 16 (target device; not yet physically validated).
- Central: iPhone running Bluefy and the Phase A sender page from PR #13.
- BLE-MIDI service: `03b80e5a-ede8-4b33-a751-6ce34ec4c700`.
- BLE-MIDI characteristic: `7772e5db-3868-4112-a1a9-f2669d106bf3`.
- The app reassembles incoming SysEx v0.3 DATA frames and sends ACK/NACK notifications.
- It keeps an 8-entry, 30-second per-connection completion cache and commits each accepted message once.

## Build

GitHub Actions builds a debug APK and publishes it as an artifact. No local computer is required for the owner. Install the APK on Android after downloading the artifact from the Actions run; Android may ask permission to install apps from the browser/files app.

## Current limits

- Test-only receiver; no FM-1, firmware, product code or Phase B.
- First target is P3 only (iPhone Bluefy central ↔ Android peripheral). P1/P2 are not covered.
- The app is not yet physically tested on the Nubia or with Bluefy.
- The Android peer now has **28 JVM tests**: 16 receiver-core, 8 inbound BLE-MIDI decoder, 3 outbound encoder, and 1 canonical v0.3 vector-conformance test. The vector runner executes 21 of the 22 repository vectors and explicitly excludes V3-20 because the spec does not define a reassembly timeout. It compares exact ACK/NACK bytes, successful commits and the defined error-counter deltas. Exact-head run [51833390691](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51833390691) passed the Android test/build workflow and uploaded the debug APK.
- See `REVIEW_UPDATE_2026-12-24.md` for the BLE packet review and `HANDOVER.md` for the current branch/validation boundaries.
- BLE-MIDI packet framing must be verified against Bluefy on-device. The peer accepts the packet shape emitted by the current PR #13 test sender, but this is not a claim of full BLE-MIDI interoperability.
- No protocol timeout/retry/backoff values are finalized here. The 30-second cache is a fixed acceptance boundary; measure the entire sender retry window including lost ACKs and backoff.


Current integration branch: `integration/android-ble-midi-peer-pr13-2026-12-25` (Draft PR #14). The historical PR #12 branch is not the integration target because its ancestry diverges from PR #13.

Validated code head: `308ba74ff1e76edfd767fa31f7b78b22546aa9c5`. APK artifact ID `17867441065`, SHA-256 `d148ef4bd6aaf594db702db10a6f526330984581dd779d41433555f80e52ade5`.
