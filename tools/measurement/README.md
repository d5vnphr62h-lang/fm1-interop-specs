# Phase A browser measurement harness

**Status: Experimental tooling proposal. No transport measurements have been run.**

## Files

- `index.html` — browser Web MIDI sender and computer-side test receiver.
- The receiver implements the v0.3 frame checksum, ordered reassembly, one active transfer, ACK/NACK, and the 8-entry / 30-second completion cache as a test peer. Its "commit" is an in-memory test event only.

## Run

Serve this directory from HTTPS or localhost. Open the page in the browser under test and grant Web MIDI SysEx access. Select the input and output ports.

For a separate computer peer, open the same page on the computer, choose **Receiver / computer peer**, connect the computer's MIDI interface, and select its input and output. Connect the two hosts with a MIDI interface/cable or a supported BLE-MIDI link. The sender side should select the host's output toward the peer and input from the peer; the receiver side selects the inverse. A virtual MIDI loopback can be used for an initial functional smoke test, but it is not a transport measurement.

## Profile runs

Select the profile label before each run:

- P1 — Android / Chrome / USB-MIDI
- P2 — Android / Chrome / BLE-MIDI
- P3 — iOS / Bluefy / BLE-MIDI

Use the payload sizes and run counts in `docs/measurement-plan.md`. The tool records the selected profile, payload size, msg_id, outcome, attempts, total duration, and last-frame-to-response duration in CSV.

The receiver log records commits, duplicate ACKs, NACKs and invalid frames. Keep sender and receiver logs together with the device/browser/OS details and the actual workload. The synthetic CPU-load toggle is only a repeatable approximation; it is not a substitute for the planned real workload (screen activity and audio playback).

## Important limitations

- This is a browser test peer, not an FM-1 implementation or production decoder.
- Stage A results characterize the tested host/browser/link combination only.
- Browser Web MIDI and SysEx support vary. If a browser does not expose `navigator.requestMIDIAccess({sysex:true})`, that profile cannot be measured with this page; do not silently substitute another browser.
- R3 (screen locked/background) and R4 (link loss) require operator-controlled runs and notes. Browser suspension can prevent the page from logging the exact interruption; use receiver-side logs and timestamps.
- No negotiated BLE MTU or connection interval is inferred. Record these only when the platform exposes them.
- No timing values are normative. Do not copy the UI defaults into `SPEC.md`.
- Do not use an FM-1 as peer in this phase. Stage B needs separate approval.

## Functional smoke test before measurements

1. Run sender and receiver on a loopback or connected computer peer.
2. Send 16, 128, 512 and 2032-byte payloads and confirm ACKs.
3. Temporarily disconnect the link during a transfer; confirm the sender records timeout/retry behavior.
4. Restore the link and verify a retransmission is committed once.
5. Verify the receiver logs a deduplicated ACK if the same completed message is retransmitted inside the cache window. Do not interpret a successful smoke test as parser or hardware conformance.
