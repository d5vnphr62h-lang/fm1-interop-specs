# FM-1 Interoperability Protocol — Proposal v0.2

**Status: Proposal — Not Implemented / Not Hardware-Validated**

This is a provisional framing and transfer contract, not a production implementation specification. Open decisions must be resolved before a conformance claim.

## 1. Layering

1. Transport adapters decode USB-MIDI 1.0 Event Packets or BLE-MIDI GATT frames.
2. A common SysEx stream decoder receives normalized MIDI bytes and collects complete F0 ... F7 messages.
3. Bounded RX buffers transfer data between execution contexts.
4. A frame parser and reassembler validate framing, fields, payload, checksum, ordering, duplicates, timeout, and transaction state.
5. The application validates the complete object and explicitly commits it to active state.

USB-MIDI Event Packets and BLE-MIDI GATT frames are not interchangeable. Decode each transport separately before common SysEx parsing. Parsing, reassembly, and application commit must run outside audio/DSP ISR and callbacks.

### SysEx stream decoding

- MIDI System Real-Time bytes (F8-FF) may appear inside a SysEx message. The decoder routes or ignores them separately; they are not stored in the frame and do not end the message.
- Any other status byte (80-F7) ends the current SysEx. F7 completes it. Any other such byte aborts it: discard the partial message and count a framing error. An aborting F0 starts a new message.

## 2. v0.2 frame

    F0 7D msg_id seq total payload[0..N-1] xor_chk F7

| Field | Contract |
|---|---|
| F0 / F7 | SysEx start and end |
| 7D | Experimental/non-commercial manufacturer ID used by this proposal |
| msg_id | 7-bit correlation identifier, 0x00–0x7F |
| seq | 7-bit zero-based frame sequence |
| total | 7-bit frame count; must be >= 1 |
| payload | 0–16 bytes in standard profile; every byte must be 7-bit |
| xor_chk | 7-bit XOR checksum |

Require 1 <= total, seq < total, and payload_length <= 16 in the standard profile.

### Checksum

    xor_7bit(msg_id, seq, total, payload...) =
        (msg_id XOR seq XOR total XOR payload[0] XOR ...) AND 0x7F

This is XOR, not CRC. Use the diagnostic counter name checksum_errors, not crc_errors.

## 3. Validation order

1. SysEx envelope and minimum frame length.
2. Manufacturer ID and field availability.
3. Payload length against profile limit, before narrowing casts or indexing.
4. Strict 7-bit validation.
5. total >= 1 and seq < total.
6. Checksum.
7. Reassembly/session rules.

Never silently mask an invalid 8-bit payload byte into 7-bit data. Reject it and increment the appropriate framing/7-bit counter.

## 4. Reassembly contract

A session is keyed by transport connection and message identifier, subject to a future transaction-ID design. Bound the number of concurrent sessions and maximum assembled size.

- First accepted frame for a new message must have seq = 0.
- Frames with seq >= total are invalid.
- A total conflicting with an existing session is rejected; preserve the existing session.
- An identical duplicate is idempotently ignored and must not be stored twice.
- A duplicate sequence carrying different payload is rejected; preserve the existing session.
- Missing, out-of-order, timed-out, aborted, and disconnected sessions need explicit outcomes.
- Reconnect must not silently resume partial state from the previous connection.
- Invalid or incomplete transfers must not mutate active application/DSP state.
- Application validation and commit are separate from transport/frame acceptance.

A single active transaction per transport connection is a possible initial constraint, not a finalized requirement.

## 5. Acknowledgement and retry

Preferred direction: message-level ACK after successful complete-message validation. Frame-level ACK remains optional only if justified by measured constraints.

Exact ACK/NACK opcodes, semantics, retry count, timeout, backoff, duplicate ACK behavior, cancellation, and transaction expiry remain open. Implementations must not invent these and claim conformance.

## 6. Buffer ownership and concurrency

- Prefer one SPSC ring per transport path.
- Use MPSC only with an explicitly designed algorithm.
- volatile is not synchronization.
- C11 atomics require target compiler/MCU support and lock-free behavior checks.
- Document physical and usable ring capacity. An empty-slot ring with 256 physical slots has 255 usable slots.
- Perform size_t bounds checks before narrowing casts.
- Guard public APIs against null pointers and invalid lengths.
- Use fixed RX rings and bounded reassembly pools; no dynamic allocation in ISR/audio callbacks.
- Keep distinct counters for overflow, dropped bytes, framing/7-bit errors, checksum errors, protocol/field errors, sequence errors, duplicate conflicts, and timeouts. Define ownership and reset behavior.

## 7. Timing and transport profiles

Any 10 ms latency target must identify its boundary: DSP-only, transport one-way, or end-to-end round trip. Profile Android Chrome USB, Android Chrome BLE, and iOS Bluefy BLE separately. No profile-specific payload, timeout, retry, or latency values are finalized.

## 8. v0.3 decisions

1. Add explicit version and type fields; decide compatibility with v0.2.
2. Define ACK/NACK opcodes and semantics.
3. Define transaction-ID reuse, wrap, expiry, and conflict boundaries.
4. Define payload and timeout limits per transport profile.
5. Define reassembly slot count and maximum assembled size.
6. Resolve license/publication status with explicit owner approval.
7. Extend fixtures only after parser and hardware test plans are agreed.

## 9. Conformance status

A schema/catalogue PASS proves only the checks actually performed on fixture files. It does not prove a production parser, transport adapter, reassembler, firmware, or physical FM-1 conforms.

## 10. Acceptance semantics for fixtures

- frame_accepted = true means the envelope, header, length, strict 7-bit validation, and checksum are valid.
- reassembly_accepted = true means this frame is newly admitted into the reassembly session and stored for its sequence.
- An identical duplicate is recognized and ignored idempotently. It is frame_accepted = true but reassembly_accepted = false; it must not be stored twice. An ACK may be retransmitted where the eventual ACK contract requires it.
- A conflicting duplicate is frame_accepted = true but reassembly_accepted = false; the existing session payload is preserved and the conflict counter increments.
