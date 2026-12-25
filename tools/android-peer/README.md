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
- The receiver core, BLE-MIDI decoder and response encoder have 26 focused JVM unit tests. A canonical v0.3 vector-conformance test has now been added, bringing the suite to 27 tests. It executes 21 of the 22 repository vectors and explicitly excludes V3-20 because the spec does not define a reassembly timeout. The runner compares exact ACK/NACK bytes, successful commits and the defined error-counter deltas. Exact-head CI for the new conformance layer is pending.
- See `REVIEW_UPDATE_2026-12-24.md` for the BLE packet review and `HANDOVER.md` for the current branch/validation boundaries.
- BLE-MIDI packet framing must be verified against Bluefy on-device. The peer accepts the packet shape emitted by the current PR #13 test sender, but this is not a claim of full BLE-MIDI interoperability.
- No protocol timeout/retry/backoff values are finalized here. The 30-second cache is a fixed acceptance boundary; measure the entire sender retry window including lost ACKs and backoff.


Current integration branch: `integration/android-ble-midi-peer-pr13-2026-12-25` (Draft PR #14). The historical PR #12 branch is not the integration target because its ancestry diverges from PR #13.
