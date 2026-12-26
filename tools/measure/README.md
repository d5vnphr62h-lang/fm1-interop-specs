# Measurement tools (phase A)

Test tools for `docs/measurement-plan.md`. Not product code, not for an FM-1. **Not yet run on any real transport.**

- `index.html`: sender, on the phone (Chrome or Bluefy).
- `receiver.html`: receiver, in Chrome on a computer (Web MIDI).
- `node test.mjs`: protocol and reporting-helper tests without hardware.
- Both browser pages retain raw JSON export and also provide CSV event export. The sender summarizes ACK/failure outcomes and response-time median, p99 and maximum. The median is the conventional midpoint (average of the two middle values for an even sample count); p99 uses nearest-rank. The receiver summarizes the maximum observed inter-frame gap and duplicate-frame count. Structured values in CSV cells are JSON-encoded.
- Sender transport/profile pairing is guarded: P1 uses Web MIDI; P2/P3 use Web Bluetooth. BLE write payload is capped at 20 bytes as a conservative default; Web Bluetooth does not expose the negotiated ATT MTU, so this is not a measured MTU value. The profile labels are test metadata, not proof of OS/device compatibility.

Both pages need a secure context: serve this folder over HTTPS, or use `http://localhost` on the computer (`python3 -m http.server`).

## Intended setups (unverified)

| Profile | Phone | Computer |
|---|---|---|
| P1 USB | Set the USB connection to "MIDI", connect the cable, pick the port under MIDI | Pick the phone's port |
| P2 Android BLE | Connect Bluetooth | A BLE-MIDI peripheral, e.g. macOS Audio MIDI Setup, Bluetooth, Advertise |
| P3 iOS BLE | Open in Bluefy, Connect Bluetooth | Same as P2 |

For every run, download the raw log on **both** sides and commit them with the summary.

To check deduplication, set "Drop every Nth ACK" on the receiver: the log must show `reack` with `commit: false`.

## Limits of the data

- Web MIDI `send` only queues bytes, so `sendMs` is not wire time; use `totalMs`.
- A browser may deliver SysEx already assembled, so interleaved real-time bytes and USB or BLE packet loss may not be visible.
- `retryWindowMs` is measured from before the first send attempt through the final outcome, conservatively including first-attempt transmission time and retry/backoff intervals. It is still a sender-side bound, not a receiver timestamp.
- The reassembly timer restarts on each stored frame.


## Sender hardening (25 December 2026)

- Validate BLE packet size (integer 5..20), complete SysEx framing, 7-bit payload bytes and timestamp input; timestamps wrap at the 13-bit BLE-MIDI boundary.
- Decode BLE-MIDI timestamps by their following SysEx/real-time status byte, including timestamp values above 0xBF.
- Validate ACK/NACK message shape: ACK has no payload; NACK has exactly one defined reason byte; both use seq=0,total=1.
- Preserve DATA sequence errors for the receiver so invalid sequence values can receive the protocol-defined NACK.
- Capture the selected transport per transfer and abort a pending response wait when the link disconnects. Do not retry onto a newly connected transport.
- Hardware BLE/MTU behaviour remains unverified. The 20-byte cap is conservative, not negotiated.
