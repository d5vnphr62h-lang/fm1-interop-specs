# P3 physical validation checklist — iPhone Bluefy ↔ Android BLE-MIDI peer

**Purpose:** validate only the Phase A P3 topology: iPhone Bluefy as BLE central and Nubia Z2462N / Android 16 as BLE-MIDI GATT peripheral.

This is a measurement checklist, not a claim that physical validation has already occurred. Do not connect or flash FM-1 firmware as part of this test.

## 1. Record the test environment

Record before connecting:

- Android device: Nubia Z2462N; exact Android build shown in Settings.
- iPhone model and iOS version.
- Bluefy version.
- Android peer APK artifact ID and SHA-256 from the exact successful Actions run.
- Sender page URL and PR #13 sender commit.
- Date/time and approximate distance between devices.

Use the conservative sender characteristic payload size of 20 bytes. The browser does not expose a trustworthy negotiated ATT MTU here; do not report the configured 20-byte value as an MTU measurement.

## 2. Peripheral startup and discovery

1. Enable Bluetooth on Android.
2. Install and open the debug APK.
3. Grant the requested Nearby Devices / Bluetooth permissions.
4. Tap **Start BLE-MIDI peripheral**.
5. Wait for the app to show **Advertising BLE-MIDI service**.
6. On iPhone, open the Phase A sender page in Bluefy over HTTPS.
7. Connect to the advertised BLE-MIDI service:
   - Service UUID: `03b80e5a-ede8-4b33-a751-6ce34ec4c700`
   - Characteristic UUID: `7772e5db-3868-4112-a1a9-f2669d106bf3`
8. The BLE scan name may be generic or absent. Select the device exposing the BLE-MIDI service; the sender filters by service UUID, not by a friendly name.
9. Confirm the Android log shows `CENTRAL_CONNECTED` and `NOTIFICATIONS enabled`.

**PASS:** service is discoverable, Bluefy connects, and the notification subscription succeeds.

## 3. Basic transfer and fragmentation

1. In the sender page, select profile **P3**, set **Payload bytes = 8**, **Transfers = 1**, then connect and start. This is a single-frame message.
2. Confirm one ACK notification and one `COMMIT` log entry.
3. Set **Payload bytes = 40**, **Transfers = 1**, and run again. This requires multiple DATA frames.
4. Confirm one ACK after completion. The Android log should show one commit for the transfer; the sender log should show the transfer outcome and timing.
5. Save the sender's raw JSON log. Confirm the Android committed byte count and SHA-256 prefix match the sender-side expected payload where both are logged.

**PASS:** the multi-frame payload is reassembled in order, committed once and ACKed only after completion. Record the observed response time; do not treat the current sender defaults as validated timeout/retry settings.

## 4. Retry and duplicate handling

The current browser sender automatically allocates a new `msg_id` for each transfer and does not expose a manual replay/conflict control. Do not claim this hardware case passed from an ordinary run.

- Duplicate/retry and cached-ID conflict behaviour are covered by the Android JVM receiver tests and canonical vectors.
- Physical duplicate-notification-loss and ID-conflict tests remain **not run** until a controlled sender fixture can replay a chosen `msg_id` and payload.

## 5. Disconnect and reconnect

1. Disconnect Bluefy while the Android peer is connected. If you can interrupt a multi-frame send before completion, record that attempt; the current sender UI does not provide a deterministic pause-between-frames control.
2. Reconnect from Bluefy.
3. Confirm the peer logs a new `CENTRAL_CONNECTED` and that advertising is available again.
4. Send a fresh transfer from sequence zero (e.g. 40 bytes).
5. Confirm a fresh commit and ACK.

**PASS:** the peer accepts a new transfer after reconnect. Mark partial-transfer interruption as **not run** if you could not reliably interrupt it mid-message.

## 6. Capture diagnostics

After each test group, tap **Copy diagnostics** in the Android peer and paste the complete snapshot into the test record. It contains connection state, notification state, receiver error counters and the recent event log.

Record separately:

- Whether any writes or notifications were lost.
- Whether Bluefy disconnected or needed manual reconnect.
- Any delay between final DATA and ACK, using sender-side timestamps if available.
- Whether the result repeated consistently across at least three attempts.

Do not infer negotiated MTU or connection interval from these application logs. Those measurements require a trustworthy platform/API or external BLE trace.

## 7. Scope of the result

A successful run validates only the tested iPhone Bluefy ↔ Nubia Android 16 P3 path and the tested app/sender revisions. It does not validate:

- Android Chrome as a BLE central.
- Android USB-MIDI / P1.
- iPhone native CoreMIDI or FM-1 USB MIDI.
- Other Android phones, iOS versions or browsers.
- Physical FM-1 hardware, firmware, or production reliability.

Keep reassembly timeout, response timeout, retry count and backoff open until repeated measurements support explicit values.
