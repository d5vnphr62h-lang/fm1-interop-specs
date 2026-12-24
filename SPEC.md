# FM-1 Interoperability Protocol — Proposal v0.3

**Status: Proposal — Not Implemented / Not Hardware-Validated**

v0.3 is not compatible with v0.2. The previous contract is kept in `docs/SPEC-v0.2.md`.

## 1. Layering and byte stream

Transport adapters (USB-MIDI 1.0, BLE-MIDI) are decoded separately into a MIDI byte stream. A common SysEx decoder collects F0 ... F7 messages; a frame parser and reassembler follow; the application validates and explicitly commits. None of this runs in audio/DSP ISR or callbacks.

- MIDI System Real-Time bytes (F8-FF) may appear inside a SysEx message. They are handled separately, not stored, and do not end the message.
- Any other status byte (80-F7) ends the current SysEx. F7 completes it. Any other such byte aborts it: discard it and count a framing error. An aborting F0 starts a new message.

## 2. Frame

    F0 7D version type msg_id seq total payload[0..N-1] xor_chk F7

| Field | Contract |
|---|---|
| 7D | Experimental/non-commercial manufacturer ID |
| version | 0x03 |
| type | 0x01 DATA, 0x02 ACK, 0x03 NACK |
| msg_id | 0x00-0x7F |
| seq | 0-based frame number |
| total | 1-127 |
| payload | 0-16 bytes, each 7-bit |
| xor_chk | see below |

A frame is 9 to 25 bytes.

### Checksum

    xor_chk = (0x2A XOR version XOR type XOR msg_id XOR seq XOR total XOR payload[0..N-1]) AND 0x7F

The constant 0x2A separates v0.3 from v0.2. A v0.2 frame with `msg_id = 0x03` can otherwise pass every v0.3 header check, because both versions XOR the same bytes. With the constant, an uncorrupted v0.2 frame never passes the v0.3 checksum. This is XOR, not CRC: it does not detect reordered bytes or all multi-bit errors.

## 3. Frame validation order

1. Envelope and minimum length (9 bytes).
2. Manufacturer ID.
3. version = 0x03. v0.2 frames are never converted or interpreted.
4. Payload length <= 16, before narrowing casts or indexing.
5. All bytes between F0 and F7 are 7-bit.
6. Checksum.
7. Known type.
8. total >= 1 and seq < total.

A frame failing steps 1-7 is dropped and counted, **without** ACK or NACK: its msg_id cannot be trusted or it is not a transfer. A DATA frame failing step 8 is rejected with NACK INVALID_FIELD. An ACK or NACK is never answered.

## 4. Transfer and reassembly

- Exactly one active transfer per transport connection, from the accepted `seq = 0` frame until ACK, NACK or disconnect. This includes application validation and commit.
- The sender is stop-and-wait: it starts no new message before it receives ACK or NACK for the current one, or abandons it.
- Frames arrive in order. The receiver accepts `seq` equal to the next expected number. The assembled message is the concatenation of the payloads.
- An identical copy of an already stored frame is ignored.
- A stored `seq` with different payload, or a `total` differing from the active transfer, rejects that frame only; the transfer is preserved. No NACK.
- A `seq` above the next expected number ends the transfer: NACK SEQUENCE.
- The receiver has a finite reassembly timeout; on expiry it discards the transfer and sends NACK TIMEOUT. Its value needs measurements and is not set.
- The receiver has a maximum assembled size (target-dependent, at most 127 x 16 = 2032 bytes). If `total x 16` exceeds it, NACK TOO_LARGE at `seq = 0`. Senders therefore plan against `total x 16`.
- A sender retransmits a whole message, starting at `seq = 0`.

### One NACK per message

After sending a NACK the receiver remembers that msg_id as *rejected* (one slot per connection) and silently ignores its further DATA frames with `seq > 0`. A `seq = 0` frame with that msg_id clears the slot and is processed normally.

- DATA `seq = 0` for another msg_id while a transfer is active: NACK BUSY; the active transfer is preserved.
- While the active message is being validated or committed, further frames of that msg_id are ignored; the pending ACK/NACK answers them.
- DATA `seq > 0` for another msg_id while a transfer is active: ignored.
- DATA `seq > 0` with no active transfer: NACK SEQUENCE, unless it is the rejected msg_id.

## 5. ACK and NACK

One response per complete message or definitive rejection, never per frame. Both use the frame format with the original `msg_id`, `seq = 0`, `total = 1`.

- **ACK** (type 0x02): empty payload. Sent only after the application has validated and committed the message.
- **NACK** (type 0x03): payload is one reason byte.

| Code | Name | Meaning | Sender may retransmit unchanged |
|---|---|---|---|
| 0x01 | INVALID_FIELD | total = 0 or seq >= total | No |
| 0x02 | SEQUENCE | Missing or unexpected frame | Yes |
| 0x03 | BUSY | Another transfer is active | Yes, later |
| 0x04 | ID_CONFLICT | msg_id in completion cache with other content | No; use another msg_id |
| 0x05 | TIMEOUT | Reassembly timed out | Yes |
| 0x06 | TOO_LARGE | Exceeds receiver's maximum size | No |
| 0x07 | APP_REJECTED | Application validation or commit failed | No |

0x00 and 0x08-0x7F are reserved. A sender treats an unknown code as "do not retransmit". A rejected message is not committed and not cached.

Response timeout, retry count and backoff need measurements and are not set.

## 6. Completion cache

Protects against committing a message twice when an ACK is lost.

- One cache per connection, **8 entries**, retention **30 s** from commit. A retransmission does not extend it. These two values are design choices, not measured limits.
- Entry: msg_id and content identity = assembled length plus SHA-256 of the assembled payload. It is computed locally and not transmitted.
- An entry is added when the application commits. When full, the oldest entry is evicted.
- When a transfer completes and its msg_id is cached: same identity, send ACK **without** validating or committing again; different identity, NACK ID_CONFLICT, keep the entry, commit nothing.

### Sender rule for msg_id reuse

A sender must not use a msg_id for different content if that msg_id is among its last 8 sent messages **and** less than 30 s have passed since it received the response for it or abandoned it. An abandoned message counts, because it may have been committed.

### Limitation

The cache is cleared on disconnect. A retransmission after reconnect can be committed again. Applications that cannot tolerate this need their own idempotent commit.

## 7. Connection lifecycle

On disconnect discard the active transfer, the rejected slot and the completion cache. Never resume a partial transfer.

## 8. Buffers and counters

Bounded, statically allocated buffers; no heap allocation in ISR or audio callbacks. See `docs/buffer-and-concurrency.md`. Keep distinct counters for overflow, dropped bytes, framing/7-bit errors, checksum errors, protocol/field errors (including unsupported version and unknown type), sequence errors, duplicate conflicts and timeouts.

## 9. Open

Reassembly timeout, response timeout, retry and backoff per transport profile (need measurements); parser and hardware validation.

## 10. Conformance

A fixture PASS proves only that the fixtures agree with the checks. It proves nothing about a decoder, parser, firmware or physical FM-1.
