# COMPLETE REVIEW PACKAGE — Android BLE-MIDI peer / FM1 Interop Phase A

**Purpose:** This document is a self-contained handover for an independent reviewer (Gemini or Claude). The reviewer must not need access to this ChatGPT conversation or to GitHub to understand the task. All source material required for this first-pass review is embedded below.

**Repository:** d5vnphr62h-lang/fm1-interop-specs  
**Date:** 2026-12-24  
**Android peer PR:** #12 (DRAFT, OPEN, NOT MERGED)  
**Android branch:** `chatgpt/android-ble-midi-peer`  
**Android head commit:** `db051a21ed1c6501c739f40c86ed0dd38c2622c2`  
**Base PR:** #10, branch `claude/measure-tools`, head `52c4e7c8f3eb324130637e454844efa537dfb8a6`  
**First target:** P3 — Nubia Z2462N (Android 16) as BLE-MIDI GATT peripheral ↔ iPhone Bluefy as Web Bluetooth central.  
**Owner has no computer.** Build must run in GitHub Actions; owner downloads APK on Android phone and installs it there.

## 1. Explicit task and ownership

The owner instructed ChatGPT to take over implementation of the Android APK because Claude is unavailable until the following day. ChatGPT owns `tools/android-peer/` and its build workflow. Claude must not make parallel edits to that directory. Gemini may perform an independent review using this package; do not assume Gemini can inspect GitHub or this conversation.

Reviewer task: inspect the full code/spec below, identify concrete defects, propose minimal patches or tests, and clearly separate:
- build correctness,
- protocol conformance,
- BLE-MIDI/GATT interoperability,
- physical device validation.

Do not claim physical validation. Do not merge any PR. Do not change firmware, product code, licenses, or start Phase B. Do not edit `tools/measure/**` as part of the Android task without coordination.

## 2. CI result — confirmed

GitHub Actions run **51598125313** completed with **success**. Job: `build`. Steps successful: checkout, Java 17 setup, Android SDK package installation, Gradle setup, `:app:assembleDebug`, and APK artifact upload.

Artifact name: `fm1-ble-midi-peer-debug-apk`  
Artifact size: 837,786 bytes  
SHA-256 reported by GitHub artifact metadata: `e8330dbda3df09fdeb94570fc8f89c22e937c81a2cc01d4a13adfe35ea15a2f6`  
Artifact retention expiry: 2027-01-07  
Run URL: https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51598125313

This proves the current source compiled and the APK artifact uploaded. It does NOT prove BLE operation on the Nubia or connection to Bluefy.

## 3. Topology and scope

- Android app is a GATT peripheral (advertiser + GATT server).
- iPhone Bluefy is GATT central and should connect to the BLE-MIDI service.
- Android receives BLE-MIDI packets, extracts SysEx, reassembles v0.3 frames and sends ACK/NACK through notifications.
- First target P3 only. P1 (Android Chrome + USB-MIDI) and P2 (Android Chrome + BLE-MIDI) are not covered by this peer.
- No second Android phone is assumed.
- No FM-1 required for this first test; no firmware work.
- No computer required by owner. GitHub Actions creates debug APK; owner installs on Android.

## 4. BLE-MIDI identifiers

- Service UUID: `03b80e5a-ede8-4b33-a751-6ce34ec4c700`
- Characteristic UUID: `7772e5db-3868-4112-a1a9-f2669d106bf3`
- CCCD UUID: `00002902-0000-1000-8000-00805f9b34fb`
- Characteristic properties: WRITE, WRITE_WITHOUT_RESPONSE, NOTIFY.
- Review whether timestamp parsing/packetization is compliant with BLE-MIDI, especially fragmented SysEx and timestamp bytes around F7. The sender implementation is included below.

## 5. Protocol v0.3 contract

The full authoritative `SPEC.md` and test-vector JSON are included below. Key summary:
- Frame: `F0 7D version type msg_id seq total payload[0..N-1] xor_chk F7`.
- Version 0x03; DATA=1, ACK=2, NACK=3.
- msg_id 0..127; seq zero-based; total 1..127.
- Payload 0..16 7-bit bytes per frame; max assembled size 2032 bytes.
- Checksum: XOR `0x2A ^ version ^ type ^ msg_id ^ seq ^ total ^ payload...`, masked with 0x7F.
- One active transfer per connection, stop-and-wait.
- ACK only after complete validation and commit.
- NACK reason codes: 1 INVALID_FIELD, 2 SEQUENCE, 3 BUSY, 4 ID_CONFLICT, 5 TIMEOUT, 6 TOO_LARGE, 7 APP_REJECTED.
- Completion cache: 8 entries, 30 seconds from commit, no extension on retransmit. Same message identity re-ACKs without a second commit; same msg_id with different data NACKs ID_CONFLICT. Cache clears on disconnect.
- Retry/backoff/response/reassembly timeout values remain open pending physical measurements. Do not invent them.
- Full retry sequence including lost ACK and backoff must remain within 30-second cache retention.

## 6. Existing PR #10 claims and limitations

PR #10 is the measurement page and browser test receiver. Its description says its v0.3 scenarios/stream vectors and simulated lost-ACK tests passed in a mocked MIDI environment (6 × 2032 bytes, 2 ACKs omitted, 6 commits, 2 re-ACKs). It explicitly says real USB/BLE, phone, and Bluefy have NOT been tested. Therefore those mock results must not be described as physical interoperability.

The full PR #10 measurement page, protocol, transport, receiver, tests, and workflow are embedded below. Review especially whether its BLE-MIDI sender packetization matches the Android peripheral implementation.

## 7. Required independent review

Please return a structured report with:
A. **Build/code issues:** Gradle/AGP compatibility, manifest permissions and API 31+ runtime permissions, Kotlin/API usage, lifecycle, threading, Android 16 behaviour.
B. **GATT:** service registration before advertising, connect/disconnect, CCCD enable/disable, notification delivery, MTU and characteristic write constraints.
C. **BLE-MIDI:** packet header, timestamp extraction, SysEx continuation, F7 framing, notification packet construction. Identify any exact byte-level mismatch with PR #10.
D. **v0.3 conformance:** validation order, frame lengths, checksum, type handling, seq gaps, identical/conflicting duplicate frames, BUSY, rejected-id handling, ID conflict, cache expiry/eviction, disconnect reset, payload-size limit.
E. **Tests to add:** exact test names, expected vectors/results, minimal source changes.
F. **Risk ranking:** blocker / high / medium / low. Do not say “works” unless evidence supports it.

Do not edit the repo or create a competing PR unless the owner explicitly asks. First send the review report and recommended patch list.

---

# APPENDIX A — Complete authoritative SPEC.md

```markdown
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

```

# APPENDIX B — Complete v0.3 test vectors

```json
{
  "protocol_version": "0.3",
  "status": "Proposed — not executed",
  "scenarios": [
    {"id":"V3-01","name":"Single-frame message","steps":[{"at_ms":0,"rx":"F0 7D 03 01 01 00 01 10 20 18 F7","tx":["F0 7D 03 02 01 00 01 2B F7"],"commit":true}]},
    {"id":"V3-02","name":"Two-frame message","steps":[{"at_ms":0,"rx":"F0 7D 03 01 01 00 02 10 20 1B F7","tx":[],"commit":false},{"at_ms":0,"rx":"F0 7D 03 01 01 01 02 30 40 5A F7","tx":["F0 7D 03 02 01 00 01 2B F7"],"commit":true}]},
    {"id":"V3-03","name":"v0.2 frame with msg_id 3 is not read as v0.3","steps":[{"at_ms":0,"rx":"F0 7D 03 01 02 00 01 01 F7","tx":[],"commit":false,"counter":"checksum_errors"}]},
    {"id":"V3-04","name":"Unsupported version","steps":[{"at_ms":0,"rx":"F0 7D 02 01 01 00 01 10 20 19 F7","tx":[],"commit":false,"counter":"protocol_errors"}]},
    {"id":"V3-05","name":"Checksum mismatch gets no NACK","steps":[{"at_ms":0,"rx":"F0 7D 03 01 01 00 01 10 20 19 F7","tx":[],"commit":false,"counter":"checksum_errors"}]},
    {"id":"V3-06","name":"Unknown type","steps":[{"at_ms":0,"rx":"F0 7D 03 04 01 00 01 10 20 1D F7","tx":[],"commit":false,"counter":"protocol_errors"}]},
    {"id":"V3-07","name":"seq not below total","steps":[{"at_ms":0,"rx":"F0 7D 03 01 01 02 02 10 20 19 F7","tx":["F0 7D 03 03 01 00 01 01 2B F7"],"commit":false,"counter":"protocol_errors"}]},
    {"id":"V3-08","name":"Retransmission is acknowledged, not committed","steps":[{"at_ms":0,"rx":"F0 7D 03 01 01 00 01 10 20 18 F7","tx":["F0 7D 03 02 01 00 01 2B F7"],"commit":true},{"at_ms":1000,"rx":"F0 7D 03 01 01 00 01 10 20 18 F7","tx":["F0 7D 03 02 01 00 01 2B F7"],"commit":false}]},
    {"id":"V3-09","name":"Multi-frame retransmission","steps":[{"at_ms":0,"rx":"F0 7D 03 01 01 00 02 10 20 1B F7","tx":[],"commit":false},{"at_ms":0,"rx":"F0 7D 03 01 01 01 02 30 40 5A F7","tx":["F0 7D 03 02 01 00 01 2B F7"],"commit":true},{"at_ms":500,"rx":"F0 7D 03 01 01 00 02 10 20 1B F7","tx":[],"commit":false},{"at_ms":500,"rx":"F0 7D 03 01 01 01 02 30 40 5A F7","tx":["F0 7D 03 02 01 00 01 2B F7"],"commit":false}]},
    {"id":"V3-10","name":"Same msg_id, other content, within retention","steps":[{"at_ms":0,"rx":"F0 7D 03 01 01 00 01 10 20 18 F7","tx":["F0 7D 03 02 01 00 01 2B F7"],"commit":true},{"at_ms":1000,"rx":"F0 7D 03 01 01 00 01 30 40 58 F7","tx":["F0 7D 03 03 01 00 01 04 2E F7"],"commit":false,"counter":"duplicate_conflicts"}]},
    {"id":"V3-11","name":"msg_id reusable after retention","steps":[{"at_ms":0,"rx":"F0 7D 03 01 01 00 01 10 20 18 F7","tx":["F0 7D 03 02 01 00 01 2B F7"],"commit":true},{"at_ms":30000,"rx":"F0 7D 03 01 01 00 01 30 40 58 F7","tx":["F0 7D 03 02 01 00 01 2B F7"],"commit":true}]},
    {"id":"V3-12","name":"Oldest entry evicted after eight newer","steps":[{"at_ms":0,"rx":"F0 7D 03 01 00 00 01 10 20 19 F7","tx":["F0 7D 03 02 00 00 01 2A F7"],"commit":true},{"at_ms":1,"rx":"F0 7D 03 01 01 00 01 10 20 18 F7","tx":["F0 7D 03 02 01 00 01 2B F7"],"commit":true},{"at_ms":2,"rx":"F0 7D 03 01 02 00 01 10 20 1B F7","tx":["F0 7D 03 02 02 00 01 28 F7"],"commit":true},{"at_ms":3,"rx":"F0 7D 03 01 03 00 01 10 20 1A F7","tx":["F0 7D 03 02 03 00 01 29 F7"],"commit":true},{"at_ms":4,"rx":"F0 7D 03 01 04 00 01 10 20 1D F7","tx":["F0 7D 03 02 04 00 01 2E F7"],"commit":true},{"at_ms":5,"rx":"F0 7D 03 01 05 00 01 10 20 1C F7","tx":["F0 7D 03 02 05 00 01 2F F7"],"commit":true},{"at_ms":6,"rx":"F0 7D 03 01 06 00 01 10 20 1F F7","tx":["F0 7D 03 02 06 00 01 2C F7"],"commit":true},{"at_ms":7,"rx":"F0 7D 03 01 07 00 01 10 20 1E F7","tx":["F0 7D 03 02 07 00 01 2D F7"],"commit":true},{"at_ms":8,"rx":"F0 7D 03 01 08 00 01 10 20 11 F7","tx":["F0 7D 03 02 08 00 01 22 F7"],"commit":true},{"at_ms":20,"rx":"F0 7D 03 01 00 00 01 30 40 59 F7","tx":["F0 7D 03 02 00 00 01 2A F7"],"commit":true}]},
    {"id":"V3-13","name":"Second transfer gets one NACK BUSY","steps":[{"at_ms":0,"rx":"F0 7D 03 01 01 00 02 10 20 1B F7","tx":[],"commit":false},{"at_ms":0,"rx":"F0 7D 03 01 02 00 02 10 20 18 F7","tx":["F0 7D 03 03 02 00 01 03 2A F7"],"commit":false},{"at_ms":0,"rx":"F0 7D 03 01 02 01 02 30 40 59 F7","tx":[],"commit":false},{"at_ms":0,"rx":"F0 7D 03 01 01 01 02 30 40 5A F7","tx":["F0 7D 03 02 01 00 01 2B F7"],"commit":true}]},
    {"id":"V3-14","name":"Missing frame gives one NACK SEQUENCE","steps":[{"at_ms":0,"rx":"F0 7D 03 01 01 00 04 10 20 1D F7","tx":[],"commit":false},{"at_ms":0,"rx":"F0 7D 03 01 01 02 04 10 20 1F F7","tx":["F0 7D 03 03 01 00 01 02 28 F7"],"commit":false,"counter":"sequence_errors"},{"at_ms":0,"rx":"F0 7D 03 01 01 03 04 10 20 1E F7","tx":[],"commit":false}]},
    {"id":"V3-15","name":"First frame lost, then retransmitted","steps":[{"at_ms":0,"rx":"F0 7D 03 01 01 01 03 10 20 1B F7","tx":["F0 7D 03 03 01 00 01 02 28 F7"],"commit":false,"counter":"sequence_errors"},{"at_ms":0,"rx":"F0 7D 03 01 01 02 03 10 20 18 F7","tx":[],"commit":false},{"at_ms":0,"rx":"F0 7D 03 01 01 00 02 10 20 1B F7","tx":[],"commit":false},{"at_ms":0,"rx":"F0 7D 03 01 01 01 02 30 40 5A F7","tx":["F0 7D 03 02 01 00 01 2B F7"],"commit":true}]},
    {"id":"V3-16","name":"Identical stored frame ignored","steps":[{"at_ms":0,"rx":"F0 7D 03 01 01 00 02 10 20 1B F7","tx":[],"commit":false},{"at_ms":0,"rx":"F0 7D 03 01 01 00 02 10 20 1B F7","tx":[],"commit":false},{"at_ms":0,"rx":"F0 7D 03 01 01 01 02 30 40 5A F7","tx":["F0 7D 03 02 01 00 01 2B F7"],"commit":true}]},
    {"id":"V3-17","name":"Conflicting stored frame preserves transfer","steps":[{"at_ms":0,"rx":"F0 7D 03 01 01 00 02 10 20 1B F7","tx":[],"commit":false},{"at_ms":0,"rx":"F0 7D 03 01 01 00 02 30 40 5B F7","tx":[],"commit":false,"counter":"duplicate_conflicts"},{"at_ms":0,"rx":"F0 7D 03 01 01 01 02 30 40 5A F7","tx":["F0 7D 03 02 01 00 01 2B F7"],"commit":true}]},
    {"id":"V3-18","name":"Application rejects, nothing cached","steps":[{"at_ms":0,"rx":"F0 7D 03 01 01 00 01 10 20 18 F7","tx":["F0 7D 03 03 01 00 01 07 2D F7"],"commit":false,"app":"reject"},{"at_ms":10,"rx":"F0 7D 03 01 01 00 01 10 20 18 F7","tx":["F0 7D 03 02 01 00 01 2B F7"],"commit":true}]},
    {"id":"V3-19","name":"Message larger than receiver maximum","max_size":32,"steps":[{"at_ms":0,"rx":"F0 7D 03 01 01 00 03 10 20 1A F7","tx":["F0 7D 03 03 01 00 01 06 2C F7"],"commit":false},{"at_ms":0,"rx":"F0 7D 03 01 01 01 03 10 20 1B F7","tx":[],"commit":false}]},
    {"id":"V3-20","name":"Reassembly timeout","steps":[{"at_ms":0,"rx":"F0 7D 03 01 01 00 02 10 20 1B F7","tx":[],"commit":false},{"at_ms":1,"timeout":true,"tx":["F0 7D 03 03 01 00 01 05 2F F7"],"commit":false,"counter":"timeouts"}]},
    {"id":"V3-21","name":"Disconnect clears the cache","steps":[{"at_ms":0,"rx":"F0 7D 03 01 01 00 01 10 20 18 F7","tx":["F0 7D 03 02 01 00 01 2B F7"],"commit":true},{"at_ms":1,"disconnect":true,"tx":[],"commit":false},{"at_ms":2,"rx":"F0 7D 03 01 01 00 01 10 20 18 F7","tx":["F0 7D 03 02 01 00 01 2B F7"],"commit":true}]},
    {"id":"V3-22","name":"Incoming ACK is never answered","steps":[{"at_ms":0,"rx":"F0 7D 03 02 01 00 01 2B F7","tx":[],"commit":false}]}
  ]
}

```

# APPENDIX C — PR #10 measurement harness sources


## tools/measure/README.md

```markdown
# Measurement tools (phase A)

Test tools for `docs/measurement-plan.md`. Not product code, not for an FM-1. **Not yet run on any real transport.**

- `index.html`: sender, on the phone (Chrome or Bluefy).
- `receiver.html`: receiver, in Chrome on a computer (Web MIDI).
- `node test.mjs`: protocol tests without hardware.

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
- `retryWindowMs` is measured by the sender from the first complete send to the final outcome, an upper bound for the 30 s cache rule.
- The reassembly timer restarts on each stored frame.

```

## tools/measure/index.html

```html
<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>v0.3 measurement sender</title>
<style>body{font:16px system-ui;margin:1rem;max-width:40rem}label{display:block;margin:.4rem 0}button{margin:.3rem .3rem .3rem 0;padding:.5rem}pre{white-space:pre-wrap;word-break:break-all;font-size:12px}</style>
<h1>v0.3 measurement sender</h1>
<p><strong>Test tool. Do not connect an FM-1 (phase B is not approved).</strong></p>
<button id="midi">List MIDI ports</button>
<label>Input <select id="in"></select></label>
<label>Output <select id="out"></select></label>
<button id="connectMidi">Connect MIDI</button>
<button id="connectBle">Connect Bluetooth</button>
<label>BLE packet size <input id="packet" type="number" value="20" min="5"></label>
<label>Profile <select id="profile"><option>P1</option><option>P2</option><option>P3</option></select></label>
<label>Run <select id="run"><option>R1</option><option>R2</option><option>R3</option><option>R4</option></select></label>
<label>Device, OS, peer <input id="notes"></label>
<p>The three values below are test settings, not protocol values.</p>
<label>Response timeout (ms) <input id="timeout" type="number" value="2000"></label>
<label>Retries <input id="retries" type="number" value="3"></label>
<label>Backoff (ms) <input id="backoff" type="number" value="500"></label>
<label>Payload bytes <input id="size" type="number" value="16" min="0" max="2032"></label>
<label>Transfers <input id="count" type="number" value="10" min="1"></label>
<button id="start">Start</button><button id="stop">Stop</button>
<button id="save">Download raw log</button>
<p id="status">Not connected</p>
<pre id="log"></pre>
<script type="module">
import { Sender } from './protocol.js';
import { midiPorts, midiLink, bleLink } from './transport.js';
import { makeLog, fillPorts } from './log.js';
const $ = id => document.getElementById(id);
const num = id => Number($(id).value);
let access, link;
$('midi').onclick = () => guard(async () => { access = await midiPorts(); fillPorts($('in'), access.inputs); fillPorts($('out'), access.outputs); });
const guard = fn => fn().catch(e => { $('status').textContent = e.message; log.add({ event: 'error', message: e.message }); });
let sender, stop = false, running = false, msgId = Math.floor(Math.random() * 128);
const settings = () => Object.fromEntries(['profile', 'run', 'notes', 'timeout', 'retries', 'backoff', 'size', 'count', 'packet'].map(id => [id, $(id).value]));
const log = makeLog($('log'), () => ({ role: 'sender', link: link?.name, settings: settings() }));
const onMessage = m => sender?.onMessage(m);
const onClose = () => { stop = true; link = null; $('status').textContent = 'Disconnected'; log.add({ event: 'disconnect' }); };
const connected = () => { $('status').textContent = `Connected, ${link.name}`; log.add({ event: 'connect', link: link.name }); };
$('connectMidi').onclick = () => guard(async () => { link = await midiLink(access, $('in').value, $('out').value, onMessage, onClose); connected(); });
$('connectBle').onclick = () => guard(async () => { link = await bleLink(num('packet'), onMessage, onClose); connected(); });
$('stop').onclick = () => { stop = true; };
$('save').onclick = () => log.download('sender');
document.addEventListener('visibilitychange', () => log.add({ event: 'visibility', state: document.visibilityState }));
$('start').onclick = () => guard(async () => {
  if (running) return;
  if (!link) throw new Error('not connected');
  running = true; stop = false;
  try {
    sender = new Sender({ send: f => link.send(f), log: e => log.add(e), responseTimeoutMs: num('timeout'), retries: num('retries'), backoffMs: num('backoff') });
    const tally = {};
    log.add({ event: 'run_start', ...settings() });
    for (let i = 0; i < num('count') && !stop; i++) {
      msgId = (msgId + 1) & 0x7F;
      const data = Array.from({ length: num('size') }, () => Math.floor(Math.random() * 128));
      const r = await sender.transfer(msgId, data);
      tally[r.outcome] = (tally[r.outcome] ?? 0) + 1;
      if (r.cacheWindowExceeded) tally.over30s = (tally.over30s ?? 0) + 1;
      $('status').textContent = `${i + 1}/${num('count')} ${JSON.stringify(tally)}`;
    }
    log.add({ event: 'run_end', stopped: stop, tally });
  } finally { running = false; }
});
</script>

```

## tools/measure/log.js

```javascript
export function makeLog(out, meta) {
  const events = [];
  let recent = [], timer = null;
  return {
    events,
    add(e) {
      const entry = { t: Math.round(performance.now() * 10) / 10, ...e };
      events.push(entry);
      // Redraw at most 4 times a second, so that logging does not slow the measurement.
      recent = [entry, ...recent.slice(0, 29)];
      timer ??= setTimeout(() => { timer = null; out.textContent = recent.map(x => JSON.stringify(x)).join('\n'); }, 250);
    },
    download(name) {
      const a = document.createElement('a');
      const body = { exported: new Date().toISOString(), userAgent: navigator.userAgent, ...meta(), events };
      a.href = URL.createObjectURL(new Blob([JSON.stringify(body)], { type: 'application/json' }));
      a.download = `${name}-${Date.now()}.json`;
      a.click();
    },
  };
}
export const fillPorts = (select, map) => select.replaceChildren(...[...map.values()].map(p => new Option(p.name, p.id)));

```

## tools/measure/protocol.js

```javascript
// v0.3 test implementation of ../../SPEC.md. Test tooling only, not product code.
export const DATA = 1, ACK = 2, NACK = 3;
export const RETRYABLE = new Set([2, 3, 5]); // SEQUENCE, BUSY, TIMEOUT
export const CACHE_ENTRIES = 8, CACHE_MS = 30000;

const checksum = body => body.reduce((x, b) => x ^ b, 0x2A) & 0x7F;

export function frame(type, msgId, seq, total, payload = []) {
  const body = [3, type, msgId, seq, total, ...payload];
  return [0xF0, 0x7D, ...body, checksum(body), 0xF7];
}

export function split(msgId, data) {
  const total = Math.max(1, Math.ceil(data.length / 16));
  if (total > 127) throw new RangeError('message exceeds 2032 bytes');
  return Array.from({ length: total }, (_, i) => frame(DATA, msgId, i, total, data.slice(i * 16, i * 16 + 16)));
}

export function parse(b) {
  const bad = counter => ({ counter });
  if (b.length < 9 || b[0] !== 0xF0 || b.at(-1) !== 0xF7 || b[1] !== 0x7D) return bad('framing_or_7bit_errors');
  if (b[2] !== 3 || b.length > 25) return bad('protocol_errors');
  if (b.slice(1, -1).some(x => x > 0x7F)) return bad('framing_or_7bit_errors');
  if (checksum(b.slice(2, -2)) !== b.at(-2)) return bad('checksum_errors');
  const [type, msgId, seq, total] = b.slice(3, 7);
  if (type < DATA || type > NACK) return bad('protocol_errors');
  return { type, msgId, seq, total, payload: b.slice(7, -2) };
}

export class StreamDecoder {
  constructor() { this.current = null; this.errors = 0; this.realtime = 0; }
  push(bytes) {
    const out = [];
    for (const b of bytes) {
      if (b >= 0xF8) { this.realtime++; continue; }
      if (b >= 0x80 && b !== 0xF7) {
        if (this.current) this.errors++;
        this.current = b === 0xF0 ? [b] : null;
      } else if (this.current) {
        this.current.push(b);
        if (b === 0xF7) { out.push(this.current); this.current = null; }
      }
    }
    return out;
  }
}

const same = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);

// Content identity is compared on the full payload, which is at least as strict as length + SHA-256.
export class Receiver {
  constructor({ maxSize = 2032, commit = () => true } = {}) {
    this.maxSize = maxSize; this.commit = commit; this.disconnect();
  }
  disconnect() { this.active = null; this.rejected = null; this.cache = []; }

  nack(msgId, reason, counter) {
    this.rejected = msgId;
    return { tx: [frame(NACK, msgId, 0, 1, [reason])], commit: false, counter, event: 'nack', msgId, reason };
  }
  timeout() {
    if (!this.active) return null;
    const { msgId } = this.active; this.active = null;
    return this.nack(msgId, 5, 'timeouts');
  }
  rx(bytes, now) {
    const drop = (counter, event = 'drop') => ({ tx: [], commit: false, counter, event });
    const f = parse(bytes);
    if (f.counter) return drop(f.counter);
    if (f.type !== DATA) return drop(undefined, 'ignored');
    const { msgId, seq, total, payload } = f;
    if (total < 1 || seq >= total) {
      if (this.active?.msgId === msgId) this.active = null;
      return this.nack(msgId, 1, 'protocol_errors');
    }
    if (seq === 0 && this.rejected === msgId) this.rejected = null;
    if (seq > 0 && this.rejected === msgId) return drop(undefined, 'ignored');
    if (this.active && this.active.msgId !== msgId) return seq === 0 ? this.nack(msgId, 3) : drop(undefined, 'ignored');
    if (!this.active) {
      if (seq) return this.nack(msgId, 2, 'sequence_errors');
      if (total * 16 > this.maxSize) return this.nack(msgId, 6);
      this.active = { msgId, total, parts: [] };
    }
    const { parts } = this.active;
    if (total !== this.active.total) return drop('sequence_errors');
    if (seq < parts.length) {
      return same(parts[seq], payload) ? drop(undefined, 'duplicate_frame') : drop('duplicate_conflicts');
    }
    if (seq > parts.length) { this.active = null; return this.nack(msgId, 2, 'sequence_errors'); }
    parts.push(payload);
    if (parts.length < total) return drop(undefined, 'stored');

    this.active = null;
    const data = parts.flat();
    this.cache = this.cache.filter(e => now - e.at < CACHE_MS);
    const ack = [frame(ACK, msgId, 0, 1)];
    const hit = this.cache.find(e => e.msgId === msgId);
    if (hit) {
      if (!same(hit.data, data)) return this.nack(msgId, 4, 'duplicate_conflicts');
      return { tx: ack, commit: false, event: 'reack', msgId, size: data.length };
    }
    if (!this.commit(data)) return this.nack(msgId, 7);
    this.cache = [...this.cache, { msgId, data, at: now }].slice(-CACHE_ENTRIES);
    return { tx: ack, commit: true, event: 'commit', msgId, size: data.length };
  }
}

// Stop-and-wait sender. send(frame) may be async; deliver incoming SysEx messages to onMessage().
export class Sender {
  constructor({ send, log = () => {}, now = () => performance.now(), responseTimeoutMs, retries, backoffMs }) {
    Object.assign(this, { send, log, now, responseTimeoutMs, retries, backoffMs });
    this.pending = null;
  }
  onMessage(bytes) {
    const f = parse(bytes);
    if (f.counter || f.type === DATA) return this.log({ event: 'unexpected_rx', counter: f.counter });
    if (!this.pending || this.pending.msgId !== f.msgId) return this.log({ event: 'stale_response', msgId: f.msgId });
    this.pending.resolve(f);
  }
  wait(msgId) {
    let timer;
    const promise = new Promise(resolve => {
      this.pending = { msgId, resolve };
    });
    return {
      promise,
      start: () => Promise.race([promise, new Promise(r => { timer = setTimeout(r, this.responseTimeoutMs, null); })])
        .finally(() => { clearTimeout(timer); this.pending = null; }),
    };
  }
  async transfer(msgId, data) {
    if (this.busy) throw new Error('stop-and-wait: transfer already running');
    this.busy = true;
    try {
      const frames = split(msgId, data);
      const begin = this.now();
      let firstSent = null;
      for (let attempt = 0; attempt <= this.retries; attempt++) {
        const waiter = this.wait(msgId); // registered first: a NACK can arrive mid-send
        let early = null;
        waiter.promise.then(f => { early = f; });
        const start = this.now();
        this.log({ event: 'attempt', msgId, attempt, size: data.length });
        for (const f of frames) {
          if (early) break;
          await this.send(f);
        }
        const sent = this.now();
        firstSent ??= sent;
        const reply = early ?? await waiter.start();
        if (early) this.pending = null;
        const done = this.now();
        // Conservative upper bound for "time since the receiver first committed".
        const retryWindowMs = attempt ? done - firstSent : 0;
        const result = {
          msgId, size: data.length, attempt, retryWindowMs, cacheWindowExceeded: retryWindowMs >= CACHE_MS,
          sendMs: sent - start, responseMs: done - sent, totalMs: done - begin,
        };
        if (reply?.type === ACK) return this.finish({ ...result, outcome: 'ack' });
        const reason = reply?.payload[0];
        this.log({ event: reply ? 'nack' : 'response_timeout', msgId, attempt, reason });
        if (reply && !RETRYABLE.has(reason)) return this.finish({ ...result, outcome: 'nack', reason });
        if (attempt === this.retries) return this.finish({ ...result, outcome: 'abandoned', reason });
        await new Promise(r => setTimeout(r, this.backoffMs));
      }
    } finally {
      this.busy = false; this.pending = null;
    }
  }
  finish(result) { this.log({ event: 'result', ...result }); return result; }
}

// BLE-MIDI packet framing for SysEx.
export function bleEncode(sysex, ms, packetSize = 20) {
  const header = 0x80 | ((ms >> 7) & 0x3F), ts = 0x80 | (ms & 0x7F);
  const stream = [ts, ...sysex.slice(0, -1), ts, 0xF7];
  const packets = [];
  for (let i = 0; i < stream.length;) {
    let end = Math.min(i + packetSize - 1, stream.length);
    // keep the final timestamp together with F7
    if (end === stream.length - 1) end--;
    packets.push([header, ...stream.slice(i, end)]);
    i = end;
  }
  return packets;
}

// Returns the MIDI bytes of one packet, without header and timestamps. SysEx and real-time only.
export function bleDecode(packet) {
  const out = [];
  for (let i = 1; i < packet.length; i++) {
    if (packet[i] < 0x80) out.push(packet[i]);
    else if (packet[i + 1] >= 0x80) out.push(packet[++i]);
  }
  return out;
}

```

## tools/measure/receiver.html

```html
<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>v0.3 test receiver</title>
<style>body{font:16px system-ui;margin:1rem;max-width:40rem}label{display:block;margin:.4rem 0}button{margin:.3rem .3rem .3rem 0;padding:.5rem}pre{white-space:pre-wrap;word-break:break-all;font-size:12px}</style>
<h1>v0.3 test receiver</h1>
<p><strong>Test tool. Do not connect an FM-1 (phase B is not approved).</strong></p>
<button id="midi">List MIDI ports</button>
<label>Input <select id="in"></select></label>
<label>Output <select id="out"></select></label>
<button id="connectMidi">Start receiving</button>
<label>Reassembly timeout, gap between frames (ms, test setting) <input id="timeout" type="number" value="2000"></label>
<label>Drop every Nth ACK, 0 = none <input id="drop" type="number" value="0" min="0"></label>
<button id="save">Download raw log</button>
<p id="status">Not connected</p>
<pre id="log"></pre>
<script type="module">
import { Receiver } from './protocol.js';
import { midiPorts, midiLink } from './transport.js';
import { makeLog, fillPorts } from './log.js';
const $ = id => document.getElementById(id);
const num = id => Number($(id).value);
let access, link;
$('midi').onclick = () => guard(async () => { access = await midiPorts(); fillPorts($('in'), access.inputs); fillPorts($('out'), access.outputs); });
const guard = fn => fn().catch(e => { $('status').textContent = e.message; log.add({ event: 'error', message: e.message }); });
const receiver = new Receiver();
let timer, lastFrame = null, acks = 0;
const tally = {};
const log = makeLog($('log'), () => ({ role: 'receiver', link: link?.name, reassemblyTimeoutMs: num('timeout'), dropEveryNthAck: num('drop'), realtimeBytes: link?.decoder.realtime, streamErrors: link?.decoder.errors, tally }));
function handle(result, gapMs) {
  const { tx, commit, counter, event, msgId, reason, size } = result;
  tally[event] = (tally[event] ?? 0) + 1;
  if (counter) tally[counter] = (tally[counter] ?? 0) + 1;
  log.add({ event, counter, msgId, reason, size, commit, gapMs });
  for (const reply of tx) {
    if (reply[3] === 2 && num('drop') && ++acks % num('drop') === 0) { log.add({ event: 'ack_dropped_on_purpose', msgId }); continue; }
    link.send(reply);
    log.add({ event: 'reply_sent', msgId, type: reply[3] });
  }
  $('status').textContent = JSON.stringify(tally);
}
function onMessage(bytes) {
  const now = performance.now();
  const gapMs = receiver.active ? Math.round((now - lastFrame) * 10) / 10 : undefined;
  lastFrame = now;
  const result = receiver.rx(bytes, now);
  handle(result, gapMs);
  if (result.event === 'stored' || !receiver.active) clearTimeout(timer);
  if (result.event === 'stored') timer = setTimeout(() => { const r = receiver.timeout(); if (r) handle(r); }, num('timeout'));
}
const onClose = () => { clearTimeout(timer); receiver.disconnect(); log.add({ event: 'disconnect' }); };
$('connectMidi').onclick = () => guard(async () => { link = await midiLink(access, $('in').value, $('out').value, onMessage, onClose); log.add({ event: 'connect', link: link.name }); $('status').textContent = `Receiving on ${link.name}`; });
$('save').onclick = () => log.download('receiver');
</script>

```

## tools/measure/test.mjs

```javascript
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import * as P from './protocol.js';

const load = n => JSON.parse(readFileSync(new URL(`../../test-vectors/${n}`, import.meta.url)));
const hex = s => s.split(' ').map(x => parseInt(x, 16));

for (const s of load('v0.3-vectors.json').scenarios) {
  let accept = true;
  const r = new P.Receiver({ maxSize: s.max_size, commit: () => accept });
  s.steps.forEach((step, n) => {
    accept = step.app !== 'reject';
    let got = { tx: [], commit: false };
    if (step.disconnect) r.disconnect();
    else if (step.timeout) got = r.timeout();
    else got = r.rx(hex(step.rx), step.at_ms);
    assert.deepEqual([got.tx, got.commit, got.counter ?? null], [step.tx.map(hex), step.commit, step.counter ?? null], `${s.id} step ${n}`);
  });
}

for (const v of load('v0.2-stream-vectors.json').vectors) {
  const d = new P.StreamDecoder();
  assert.deepEqual(v.chunks.flatMap(c => d.push(hex(c))), v.expected.messages.map(hex), v.id);
  assert.equal(d.errors, v.expected.counter_delta.framing_or_7bit_errors ?? 0, v.id);
}

for (const size of [20, 21, 23, 64]) {
  for (let len = 0; len <= 16; len++) {
    const f = P.frame(P.DATA, 5, 0, 1, Array.from({ length: len }, (_, i) => i));
    const packets = P.bleEncode(f, 8000, size);
    assert.ok(packets.every(p => p.length <= size && p.length > 1));
    assert.deepEqual(new P.StreamDecoder().push(packets.flatMap(P.bleDecode)), [f], `ble ${size}/${len}`);
  }
}

// Lost ACKs: the retransmission is acknowledged again and committed once.
async function run(lose, retries = 3) {
  let commits = 0, acks = 0;
  const r = new P.Receiver({ commit: () => (commits++, true) });
  const events = [];
  const s = new P.Sender({
    responseTimeoutMs: 20, retries, backoffMs: 1, log: e => events.push(e),
    send: f => { const o = r.rx(f, Date.now()); for (const t of o.tx) if (++acks > lose) queueMicrotask(() => s.onMessage(t)); },
  });
  const result = await s.transfer(9, Array.from({ length: 100 }, (_, i) => i & 0x7F));
  return { result, commits };
}
let t = await run(2);
assert.deepEqual([t.result.outcome, t.result.attempt, t.commits], ['ack', 2, 1]);
t = await run(99, 1);
assert.deepEqual([t.result.outcome, t.commits], ['abandoned', 1]);
assert.throws(() => P.split(1, new Array(2033).fill(0)), RangeError);
console.log('PASS: measurement tool tests (no hardware, no transport)');

```

## tools/measure/transport.js

```javascript
// Web MIDI and Web Bluetooth (BLE-MIDI) links. Both deliver complete SysEx messages.
import { StreamDecoder, bleEncode, bleDecode } from './protocol.js';

const SERVICE = '03b80e5a-ede8-4b33-a751-6ce34ec4c700';
const CHARACTERISTIC = '7772e5db-3868-4112-a1a9-f2669d106bf3';

export async function midiPorts() {
  if (!navigator.requestMIDIAccess) throw new Error('Web MIDI is not available in this browser');
  return navigator.requestMIDIAccess({ sysex: true });
}

export async function midiLink(access, inId, outId, onMessage, onClose) {
  const input = access.inputs.get(inId), output = access.outputs.get(outId);
  if (!input || !output) throw new Error('select an input and an output');
  const decoder = new StreamDecoder();
  input.onmidimessage = e => decoder.push(e.data).forEach(onMessage);
  access.onstatechange = e => { if (e.port.state === 'disconnected' && (e.port.id === inId || e.port.id === outId)) onClose(); };
  await Promise.all([input.open(), output.open()]);
  return { name: `midi: ${input.name} / ${output.name}`, decoder, send: f => output.send(f) };
}

export async function bleLink(packetSize, onMessage, onClose) {
  if (!navigator.bluetooth) throw new Error('Web Bluetooth is not available in this browser');
  const device = await navigator.bluetooth.requestDevice({ filters: [{ services: [SERVICE] }] });
  device.addEventListener('gattserverdisconnected', onClose);
  const server = await device.gatt.connect();
  const ch = await (await server.getPrimaryService(SERVICE)).getCharacteristic(CHARACTERISTIC);
  const decoder = new StreamDecoder();
  ch.addEventListener('characteristicvaluechanged', e => {
    decoder.push(bleDecode(new Uint8Array(e.target.value.buffer))).forEach(onMessage);
  });
  await ch.startNotifications();
  return {
    name: `ble: ${device.name}`, decoder,
    async send(f) {
      for (const p of bleEncode(f, Math.floor(performance.now()) & 0x1FFF, packetSize)) {
        await ch.writeValueWithoutResponse(new Uint8Array(p));
      }
    },
  };
}

```

## .github/workflows/measure-tools.yml

```yaml
name: Test measurement tools

on:
  push:
    branches: [main]
    paths: ["tools/measure/**", "test-vectors/**", ".github/workflows/measure-tools.yml"]
  pull_request:
    paths: ["tools/measure/**", "test-vectors/**", ".github/workflows/measure-tools.yml"]
  workflow_dispatch:

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: "22"
      - run: node tools/measure/test.mjs

```

# APPENDIX D — Android peer source and build files

## tools/android-peer/README.md

```markdown
# Android BLE-MIDI peer (Phase A)

This is a test-only Android BLE-MIDI GATT peripheral for the phone-only Phase A setup.

- Peripheral: Nubia Z2462N / Android 16 (target device; not yet physically validated).
- Central: iPhone running Bluefy and the existing Phase A sender page from PR #10.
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
- BLE-MIDI packet framing must be verified against Bluefy on-device. The peer accepts the packet shape emitted by the current PR #10 test sender, but this is not a claim of full BLE-MIDI interoperability.
- No protocol timeout/retry/backoff values are finalized here. The 30-second cache is a fixed acceptance boundary; measure the entire sender retry window including lost ACKs and backoff.

```

## tools/android-peer/settings.gradle.kts

```kotlin
pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "Fm1BleMidiPeer"
include(":app")

```

## tools/android-peer/build.gradle.kts

```kotlin
plugins {
    id("com.android.application") version "8.10.1" apply false
    id("org.jetbrains.kotlin.android") version "2.1.20" apply false
}

```

## tools/android-peer/gradle.properties

```kotlin
org.gradle.jvmargs=-Xmx2g -Dfile.encoding=UTF-8
android.useAndroidX=true
kotlin.code.style=official

```

## tools/android-peer/app/build.gradle.kts

```kotlin
plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "org.fm1interop.blepeer"
    compileSdk = 36

    defaultConfig {
        applicationId = "org.fm1interop.blepeer"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
        testInstrumentationRunner = "android.test.InstrumentationTestRunner"
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}

```

## tools/android-peer/app/src/main/AndroidManifest.xml

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-feature android:name="android.hardware.bluetooth_le" android:required="true" />
    <uses-permission android:name="android.permission.BLUETOOTH" android:maxSdkVersion="30" />
    <uses-permission android:name="android.permission.BLUETOOTH_ADMIN" android:maxSdkVersion="30" />
    <uses-permission android:name="android.permission.BLUETOOTH_ADVERTISE" />
    <uses-permission android:name="android.permission.BLUETOOTH_CONNECT" />

    <application
        android:allowBackup="false"
        android:label="FM1 BLE-MIDI Peer"
        android:theme="@android:style/Theme.Material.Light.NoActionBar">
        <activity
            android:name=".MainActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>

```

## tools/android-peer/app/src/main/java/org/fm1interop/blepeer/MainActivity.kt

```kotlin
package org.fm1interop.blepeer

import android.Manifest
import android.app.Activity
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothManager
import android.bluetooth.BluetoothServerSocket
import android.bluetooth.le.AdvertiseCallback
import android.bluetooth.le.AdvertiseSettings
import android.bluetooth.le.AdvertisingSet
import android.bluetooth.le.AdvertisingSetCallback
import android.bluetooth.le.AdvertisingSetParameters
import android.bluetooth.le.BluetoothLeAdvertiser
import android.bluetooth.BluetoothGatt
import android.bluetooth.BluetoothGattCharacteristic
import android.bluetooth.BluetoothGattDescriptor
import android.bluetooth.BluetoothGattServer
import android.bluetooth.BluetoothGattServerCallback
import android.bluetooth.BluetoothGattService
import android.bluetooth.BluetoothProfile
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.os.ParcelUuid
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.security.MessageDigest
import java.util.ArrayDeque
import java.util.UUID

/**
 * Phone-only Phase A peer. Test tooling only; it is not an FM-1 implementation.
 * Implements the BLE-MIDI GATT peripheral role and the v0.3 DATA/ACK/NACK subset
 * needed to exercise the Bluefy central path.
 */
class MainActivity : Activity() {
    private val serviceUuid = UUID.fromString("03b80e5a-ede8-4b33-a751-6ce34ec4c700")
    private val midiUuid = UUID.fromString("7772e5db-3868-4112-a1a9-f2669d106bf3")
    private val cccdUuid = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb")
    private lateinit var status: TextView
    private lateinit var logView: TextView
    private lateinit var toggle: Button
    private var gatt: BluetoothGattServer? = null
    private var advertiser: BluetoothLeAdvertiser? = null
    private var activeDevice: android.bluetooth.BluetoothDevice? = null
    private var midiCharacteristic: BluetoothGattCharacteristic? = null
    private var advertising = false
    private var notificationsEnabled = false
    private val logLines = ArrayDeque<String>()
    private val receiver = V03Receiver { bytes ->
        log("COMMIT size=${bytes.size} sha256=${sha256(bytes).take(16)}")
    }
    private val sysex = ArrayList<Byte>()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(24, 24, 24, 24)
        }
        status = TextView(this).apply { textSize = 17f; text = "Stopped" }
        toggle = Button(this).apply {
            text = "Start BLE-MIDI peripheral"
            setOnClickListener { if (advertising) stopPeer() else startPeer() }
        }
        val note = TextView(this).apply {
            text = "Phase A test peer only. Connect from iPhone Bluefy. No FM-1 / firmware."
            textSize = 14f
        }
        logView = TextView(this).apply { textSize = 12f }
        val scroll = ScrollView(this).apply { addView(logView) }
        root.addView(status)
        root.addView(toggle)
        root.addView(note)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        setContentView(root)
        ensurePermissions()
    }

    private fun ensurePermissions() {
        if (Build.VERSION.SDK_INT >= 31) {
            val missing = arrayOf(Manifest.permission.BLUETOOTH_ADVERTISE, Manifest.permission.BLUETOOTH_CONNECT)
                .filter { checkSelfPermission(it) != PackageManager.PERMISSION_GRANTED }
            if (missing.isNotEmpty()) requestPermissions(missing.toTypedArray(), 40)
        }
    }

    private fun hasBluetoothPermissions(): Boolean =
        Build.VERSION.SDK_INT < 31 ||
            (checkSelfPermission(Manifest.permission.BLUETOOTH_ADVERTISE) == PackageManager.PERMISSION_GRANTED &&
             checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT) == PackageManager.PERMISSION_GRANTED)

    private fun startPeer() {
        if (!hasBluetoothPermissions()) {
            status.text = "Bluetooth permissions required"
            ensurePermissions()
            return
        }
        val manager = getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager
        val adapter = manager.adapter
        if (adapter == null || !adapter.isEnabled) {
            status.text = "Bluetooth is unavailable or switched off"
            return
        }
        advertiser = adapter.bluetoothLeAdvertiser
        if (advertiser == null) {
            status.text = "BLE advertising is not supported on this device"
            return
        }
        val service = BluetoothGattService(serviceUuid, BluetoothGattService.SERVICE_TYPE_PRIMARY)
        midiCharacteristic = BluetoothGattCharacteristic(
            midiUuid,
            BluetoothGattCharacteristic.PROPERTY_WRITE or
                BluetoothGattCharacteristic.PROPERTY_WRITE_NO_RESPONSE or
                BluetoothGattCharacteristic.PROPERTY_NOTIFY,
            BluetoothGattCharacteristic.PERMISSION_WRITE
        )
        midiCharacteristic!!.addDescriptor(
            BluetoothGattDescriptor(cccdUuid, BluetoothGattDescriptor.PERMISSION_READ or BluetoothGattDescriptor.PERMISSION_WRITE)
        )
        service.addCharacteristic(midiCharacteristic)
        gatt = manager.openGattServer(this, serverCallback)
        if (gatt?.addService(service) != true) {
            status.text = "Could not register BLE-MIDI GATT service"
            return
        }
        status.text = "Registering BLE-MIDI GATT service…"
        log("Registering service $serviceUuid")
    }

    private fun beginAdvertising() {
        val settings = AdvertiseSettings.Builder()
            .setAdvertiseMode(AdvertiseSettings.ADVERTISE_MODE_LOW_LATENCY)
            .setTxPowerLevel(AdvertiseSettings.ADVERTISE_TX_POWER_MEDIUM)
            .setConnectable(true)
            .setTimeout(0)
            .build()
        val data = android.bluetooth.le.AdvertiseData.Builder()
            .setIncludeDeviceName(false)
            .addServiceUuid(ParcelUuid(serviceUuid))
            .build()
        advertiser?.startAdvertising(settings, data, advertiseCallback)
        status.text = "Starting BLE-MIDI peripheral…"
    }

    private val advertiseCallback = object : AdvertiseCallback() {
        override fun onStartSuccess(settingsInEffect: AdvertiseSettings) {
            advertising = true
            runOnUiThread {
                status.text = "Advertising: FM1-BLE-PEER"
                toggle.text = "Stop peripheral"
                log("Advertising started")
            }
        }
        override fun onStartFailure(errorCode: Int) {
            runOnUiThread {
                status.text = "Advertising failed: $errorCode"
                log("ADVERTISE_FAIL code=$errorCode")
                gatt?.close(); gatt = null
            }
        }
    }

    private val serverCallback = object : BluetoothGattServerCallback() {
        override fun onServiceAdded(statusCode: Int, service: BluetoothGattService) {
            if (service.uuid != serviceUuid) return
            if (statusCode == BluetoothGatt.GATT_SUCCESS) {
                runOnUiThread { beginAdvertising() }
            } else {
                runOnUiThread {
                    status.text = "GATT service registration failed: $statusCode"
                    log("SERVICE_ADD_FAIL code=$statusCode")
                }
            }
        }

        override fun onConnectionStateChange(device: android.bluetooth.BluetoothDevice, statusCode: Int, newState: Int) {
            runOnUiThread {
                if (newState == BluetoothProfile.STATE_CONNECTED) {
                    activeDevice = device
                    receiver.resetConnection()
                    sysex.clear()
                    notificationsEnabled = false
                    log("CENTRAL_CONNECTED")
                    status.text = "Connected: ${device.address}"
                } else if (newState == BluetoothProfile.STATE_DISCONNECTED) {
                    activeDevice = null
                    receiver.resetConnection()
                    sysex.clear()
                    log("CENTRAL_DISCONNECTED")
                    status.text = if (advertising) "Advertising: FM1-BLE-PEER" else "Stopped"
                }
            }
        }

        override fun onCharacteristicWriteRequest(
            device: android.bluetooth.BluetoothDevice,
            requestId: Int,
            characteristic: BluetoothGattCharacteristic,
            preparedWrite: Boolean,
            responseNeeded: Boolean,
            offset: Int,
            value: ByteArray
        ) {
            if (characteristic.uuid != midiUuid || preparedWrite || offset != 0) {
                if (responseNeeded) gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_REQUEST_NOT_SUPPORTED, offset, null)
                return
            }
            if (responseNeeded) gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_SUCCESS, 0, null)
            runOnUiThread { handleBlePacket(value) }
        }

        override fun onDescriptorWriteRequest(
            device: android.bluetooth.BluetoothDevice,
            requestId: Int,
            descriptor: BluetoothGattDescriptor,
            preparedWrite: Boolean,
            responseNeeded: Boolean,
            offset: Int,
            value: ByteArray
        ) {
            if (descriptor.uuid == cccdUuid && value.size >= 2) {
                notificationsEnabled = value[0].toInt() == 1
                @Suppress("DEPRECATION")
                descriptor.value = value
                if (responseNeeded) gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_SUCCESS, 0, null)
                log("NOTIFICATIONS ${if (notificationsEnabled) "enabled" else "disabled"}")
            } else if (responseNeeded) {
                gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_REQUEST_NOT_SUPPORTED, offset, null)
            }
        }
    }

    private fun handleBlePacket(packet: ByteArray) {
        if (packet.isEmpty() || ((packet[0].toInt() and 0xC0) != 0x80)) {
            log("DROP invalid BLE-MIDI packet")
            return
        }
        val bytes = ArrayList<Byte>()
        var i = 1
        // BLE-MIDI timestamp immediately follows the packet header. The existing
        // browser test encoder may omit a fresh timestamp on continuation packets;
        // accept both forms so this peer can expose that behavior in the test log.
        if (i < packet.size && packet[i].toInt() and 0x80 != 0) i++
        while (i < packet.size) {
            val b = packet[i]
            // A timestamp may precede the terminating F7 in a SysEx packet.
            if (i + 1 < packet.size && (b.toInt() and 0x80) != 0 && (packet[i + 1].toInt() and 0xFF) == 0xF7) {
                i++
                continue
            }
            bytes.add(b)
            i++
        }
        for (b in bytes) {
            val v = b.toInt() and 0xFF
            if (v == 0xF0) {
                sysex.clear()
                sysex.add(b)
            } else if (sysex.isNotEmpty()) {
                sysex.add(b)
                if (v == 0xF7) {
                    val result = receiver.accept(sysex.toByteArray())
                    if (result != null) notifyCentral(encodeBleMidi(result))
                    sysex.clear()
                }
            } else if (v >= 0xF8) {
                log("REALTIME 0x${v.toString(16)}")
            }
        }
    }

    private fun notifyCentral(packet: ByteArray) {
        if (!notificationsEnabled) {
            log("ACK/NACK not sent: central has not enabled notifications")
            return
        }
        val server = gatt ?: return
        val device = activeDevice ?: return
        val characteristic = midiCharacteristic ?: return
        if (Build.VERSION.SDK_INT >= 33) {
            server.notifyCharacteristicChanged(device, characteristic, false, packet)
        } else {
            @Suppress("DEPRECATION")
            characteristic.value = packet
            @Suppress("DEPRECATION")
            server.notifyCharacteristicChanged(device, characteristic, false)
        }
        log("NOTIFY bytes=${packet.size}")
    }

    private fun encodeBleMidi(sysexMessage: ByteArray): ByteArray {
        val ms = (android.os.SystemClock.elapsedRealtime() and 0x1FFF).toInt()
        val header = (0x80 or ((ms shr 7) and 0x3F)).toByte()
        val timestamp = (0x80 or (ms and 0x7F)).toByte()
        return byteArrayOf(header, timestamp) + sysexMessage
    }

    private fun stopPeer() {
        if (!hasBluetoothPermissions()) return
        try { advertiser?.stopAdvertising(advertiseCallback) } catch (_: Exception) {}
        gatt?.close()
        gatt = null
        activeDevice = null
        advertising = false
        notificationsEnabled = false
        status.text = "Stopped"
        toggle.text = "Start BLE-MIDI peripheral"
        log("Stopped")
    }

    private fun log(message: String) {
        val line = "${System.currentTimeMillis()} $message"
        logLines.addFirst(line)
        while (logLines.size > 80) logLines.removeLast()
        runOnUiThread { logView.text = logLines.joinToString("\n") }
    }

    private fun sha256(bytes: ByteArray): String =
        MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }

    override fun onDestroy() {
        stopPeer()
        super.onDestroy()
    }
}

/** Minimal v0.3 receiver for DATA frames, stop-and-wait, and 8-entry/30 s dedup cache. */
private class V03Receiver(private val commit: (ByteArray) -> Unit) {
    private data class CacheEntry(val id: Int, val data: ByteArray, val at: Long)
    private var activeId = -1
    private var total = 0
    private val parts = ArrayList<ByteArray>()
    private val cache = ArrayDeque<CacheEntry>()
    private var rejectedId = -1

    fun resetConnection() {
        activeId = -1; total = 0; parts.clear(); cache.clear(); rejectedId = -1
    }

    fun accept(frame: ByteArray): ByteArray? {
        fun nack(id: Int, reason: Int): ByteArray {
            rejectedId = id
            return makeFrame(3, id, 0, 1, byteArrayOf(reason.toByte()))
        }
        if (frame.size < 9 || frame.size > 25 || (frame[0].toInt() and 0xFF) != 0xF0 ||
            (frame[1].toInt() and 0xFF) != 0x7D || (frame.last().toInt() and 0xFF) != 0xF7) {
            logDrop("bad envelope"); return null
        }
        val body = frame.sliceArray(2 until frame.size - 2).map { it.toInt() and 0xFF }
        if (body.size < 5 || body[0] != 3 || body.any { it > 0x7F }) {
            logDrop("bad version/7-bit"); return null
        }
        var check = 0x2A
        body.forEach { check = check xor it }
        if ((check and 0x7F) != (frame[frame.size - 2].toInt() and 0x7F)) {
            logDrop("checksum"); return null
        }
        val type = body[1]; val id = body[2]; val seq = body[3]; val count = body[4]
        val payload = body.drop(5).map { it.toByte() }.toByteArray()
        if (type != 1) return null
        if (count !in 1..127 || seq >= count) {
            if (activeId == id) { activeId = -1; parts.clear() }
            rejectedId = id
            return nack(id, 1)
        }
        if (seq == 0 && rejectedId == id) rejectedId = -1
        if (seq > 0 && rejectedId == id) return null
        if (activeId != -1 && activeId != id) return if (seq == 0) nack(id, 3) else null
        if (activeId == -1) {
            if (seq != 0) return nack(id, 2)
            if (count * 16 > 2032) return nack(id, 6)
            activeId = id; total = count; parts.clear()
        }
        if (count != total) return null
        if (seq < parts.size) {
            if (!parts[seq].contentEquals(payload)) return null
            return null
        }
        if (seq > parts.size) {
            activeId = -1; parts.clear(); rejectedId = id
            return nack(id, 2)
        }
        parts.add(payload)
        if (parts.size < total) return null
        val assembled = parts.fold(ByteArray(0)) { acc, part -> acc + part }
        activeId = -1; total = 0; parts.clear()
        val now = android.os.SystemClock.elapsedRealtime()
        while (cache.isNotEmpty() && now - cache.first().at >= 30_000) cache.removeFirst()
        val hit = cache.firstOrNull { it.id == id }
        if (hit != null) {
            return if (hit.data.contentEquals(assembled)) makeFrame(2, id, 0, 1, byteArrayOf())
            else nack(id, 4)
        }
        commit(assembled)
        cache.addLast(CacheEntry(id, assembled, now))
        while (cache.size > 8) cache.removeFirst()
        return makeFrame(2, id, 0, 1, byteArrayOf())
    }

    private fun makeFrame(type: Int, id: Int, seq: Int, total: Int, payload: ByteArray): ByteArray {
        val body = byteArrayOf(3, type.toByte(), id.toByte(), seq.toByte(), total.toByte()) + payload
        var check = 0x2A
        body.forEach { check = check xor (it.toInt() and 0xFF) }
        return byteArrayOf(0xF0.toByte(), 0x7D) + body + byteArrayOf((check and 0x7F).toByte(), 0xF7.toByte())
    }

    private fun logDrop(why: String) { /* parser drops are intentionally silent on wire */ }
}

```

## .github/workflows/build-android-peer.yml

```yaml
name: Build Android BLE-MIDI peer

on:
  push:
    paths:
      - "tools/android-peer/**"
      - ".github/workflows/build-android-peer.yml"
  pull_request:
    paths:
      - "tools/android-peer/**"
      - ".github/workflows/build-android-peer.yml"
  workflow_dispatch:

permissions:
  contents: read

jobs:
  build:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v5
        with:
          distribution: temurin
          java-version: "17"
      - name: Install Android SDK packages
        env:
          ANDROID_HOME: /usr/local/lib/android/sdk
        run: |
          SDKMANAGER="$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager"
          yes | "$SDKMANAGER" --licenses
          "$SDKMANAGER" --install "platform-tools" "platforms;android-36" "build-tools;36.0.0"
      - uses: gradle/actions/setup-gradle@v4
        with:
          gradle-version: "8.11.1"
      - name: Build debug APK
        working-directory: tools/android-peer
        run: gradle --no-daemon :app:assembleDebug
      - name: Upload APK
        uses: actions/upload-artifact@v4
        with:
          name: fm1-ble-midi-peer-debug-apk
          path: tools/android-peer/app/build/outputs/apk/debug/app-debug.apk
          if-no-files-found: error
          retention-days: 14

```

---
End of complete review package. Embedded source files were fetched from the branch refs stated above on 2026-12-24.
---

# APPENDIX D — Current BLE-MIDI transport implementation (24 Dec 2026)

Current code head: `3b1c9395b2ce8f3a497d54190f219f9ab6e637bf`.

PR #12 remains Draft/open/unmerged. The current review update is `tools/android-peer/REVIEW_UPDATE_2026-12-24.md`.

## Current MainActivity.kt

```kotlin
package org.fm1interop.blepeer

import android.Manifest
import android.app.Activity
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothManager
import android.bluetooth.BluetoothServerSocket
import android.bluetooth.le.AdvertiseCallback
import android.bluetooth.le.AdvertiseSettings
import android.bluetooth.le.AdvertisingSet
import android.bluetooth.le.AdvertisingSetCallback
import android.bluetooth.le.AdvertisingSetParameters
import android.bluetooth.le.BluetoothLeAdvertiser
import android.bluetooth.BluetoothGatt
import android.bluetooth.BluetoothGattCharacteristic
import android.bluetooth.BluetoothGattDescriptor
import android.bluetooth.BluetoothGattServer
import android.bluetooth.BluetoothGattServerCallback
import android.bluetooth.BluetoothGattService
import android.bluetooth.BluetoothProfile
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.os.ParcelUuid
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.security.MessageDigest
import java.util.ArrayDeque
import java.util.UUID

/**
 * Phone-only Phase A peer. Test tooling only; it is not an FM-1 implementation.
 * Implements the BLE-MIDI GATT peripheral role and the v0.3 DATA/ACK/NACK subset
 * needed to exercise the Bluefy central path.
 */
class MainActivity : Activity() {
    private val serviceUuid = UUID.fromString("03b80e5a-ede8-4b33-a751-6ce34ec4c700")
    private val midiUuid = UUID.fromString("7772e5db-3868-4112-a1a9-f2669d106bf3")
    private val cccdUuid = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb")
    private lateinit var status: TextView
    private lateinit var logView: TextView
    private lateinit var toggle: Button
    private var gatt: BluetoothGattServer? = null
    private var advertiser: BluetoothLeAdvertiser? = null
    private var activeDevice: android.bluetooth.BluetoothDevice? = null
    private var midiCharacteristic: BluetoothGattCharacteristic? = null
    private var advertising = false
    private var notificationsEnabled = false
    private val logLines = ArrayDeque<String>()
    private val receiver = V03ReceiverCore(nowMs = { android.os.SystemClock.elapsedRealtime() }) { bytes ->
        log("COMMIT size=${bytes.size} sha256=${sha256(bytes).take(16)}")
        true
    }
    private val sysex = ArrayList<Byte>()
    private val bleMidiDecoder = BleMidiSysExPacketDecoder()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(24, 24, 24, 24)
        }
        status = TextView(this).apply { textSize = 17f; text = "Stopped" }
        toggle = Button(this).apply {
            text = "Start BLE-MIDI peripheral"
            setOnClickListener { if (advertising) stopPeer() else startPeer() }
        }
        val note = TextView(this).apply {
            text = "Phase A test peer only. Connect from iPhone Bluefy. No FM-1 / firmware."
            textSize = 14f
        }
        logView = TextView(this).apply { textSize = 12f }
        val scroll = ScrollView(this).apply { addView(logView) }
        root.addView(status)
        root.addView(toggle)
        root.addView(note)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        setContentView(root)
        ensurePermissions()
    }

    private fun ensurePermissions() {
        if (Build.VERSION.SDK_INT >= 31) {
            val missing = arrayOf(Manifest.permission.BLUETOOTH_ADVERTISE, Manifest.permission.BLUETOOTH_CONNECT)
                .filter { checkSelfPermission(it) != PackageManager.PERMISSION_GRANTED }
            if (missing.isNotEmpty()) requestPermissions(missing.toTypedArray(), 40)
        }
    }

    private fun hasBluetoothPermissions(): Boolean =
        Build.VERSION.SDK_INT < 31 ||
            (checkSelfPermission(Manifest.permission.BLUETOOTH_ADVERTISE) == PackageManager.PERMISSION_GRANTED &&
             checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT) == PackageManager.PERMISSION_GRANTED)

    private fun startPeer() {
        if (!hasBluetoothPermissions()) {
            status.text = "Bluetooth permissions required"
            ensurePermissions()
            return
        }
        val manager = getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager
        val adapter = manager.adapter
        if (adapter == null || !adapter.isEnabled) {
            status.text = "Bluetooth is unavailable or switched off"
            return
        }
        advertiser = adapter.bluetoothLeAdvertiser
        if (advertiser == null) {
            status.text = "BLE advertising is not supported on this device"
            return
        }
        val service = BluetoothGattService(serviceUuid, BluetoothGattService.SERVICE_TYPE_PRIMARY)
        midiCharacteristic = BluetoothGattCharacteristic(
            midiUuid,
            BluetoothGattCharacteristic.PROPERTY_READ or
                BluetoothGattCharacteristic.PROPERTY_WRITE or
                BluetoothGattCharacteristic.PROPERTY_WRITE_NO_RESPONSE or
                BluetoothGattCharacteristic.PROPERTY_NOTIFY,
            BluetoothGattCharacteristic.PERMISSION_READ or BluetoothGattCharacteristic.PERMISSION_WRITE
        )
        midiCharacteristic!!.addDescriptor(
            BluetoothGattDescriptor(cccdUuid, BluetoothGattDescriptor.PERMISSION_READ or BluetoothGattDescriptor.PERMISSION_WRITE)
        )
        service.addCharacteristic(midiCharacteristic)
        gatt = manager.openGattServer(this, serverCallback)
        if (gatt?.addService(service) != true) {
            status.text = "Could not register BLE-MIDI GATT service"
            return
        }
        status.text = "Registering BLE-MIDI GATT service…"
        log("Registering service $serviceUuid")
    }

    private fun beginAdvertising() {
        val settings = AdvertiseSettings.Builder()
            .setAdvertiseMode(AdvertiseSettings.ADVERTISE_MODE_LOW_LATENCY)
            .setTxPowerLevel(AdvertiseSettings.ADVERTISE_TX_POWER_MEDIUM)
            .setConnectable(true)
            .setTimeout(0)
            .build()
        val data = android.bluetooth.le.AdvertiseData.Builder()
            .setIncludeDeviceName(false)
            .addServiceUuid(ParcelUuid(serviceUuid))
            .build()
        advertiser?.startAdvertising(settings, data, advertiseCallback)
        status.text = "Starting BLE-MIDI peripheral…"
    }

    private val advertiseCallback = object : AdvertiseCallback() {
        override fun onStartSuccess(settingsInEffect: AdvertiseSettings) {
            advertising = true
            runOnUiThread {
                status.text = "Advertising: FM1-BLE-PEER"
                toggle.text = "Stop peripheral"
                log("Advertising started")
            }
        }
        override fun onStartFailure(errorCode: Int) {
            runOnUiThread {
                status.text = "Advertising failed: $errorCode"
                log("ADVERTISE_FAIL code=$errorCode")
                gatt?.close(); gatt = null
            }
        }
    }

    private val serverCallback = object : BluetoothGattServerCallback() {
        override fun onCharacteristicReadRequest(
            device: android.bluetooth.BluetoothDevice,
            requestId: Int,
            offset: Int,
            characteristic: BluetoothGattCharacteristic
        ) {
            if (characteristic.uuid != midiUuid || offset != 0) {
                gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_REQUEST_NOT_SUPPORTED, offset, null)
                return
            }
            // BLE-MIDI 1.0 requires an empty response to the initial
            // MIDI I/O characteristic read after connection.
            gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_SUCCESS, 0, byteArrayOf())
            log("CHARACTERISTIC_READ empty response")
        }

        override fun onServiceAdded(statusCode: Int, service: BluetoothGattService) {
            if (service.uuid != serviceUuid) return
            if (statusCode == BluetoothGatt.GATT_SUCCESS) {
                runOnUiThread { beginAdvertising() }
            } else {
                runOnUiThread {
                    status.text = "GATT service registration failed: $statusCode"
                    log("SERVICE_ADD_FAIL code=$statusCode")
                }
            }
        }

        override fun onConnectionStateChange(device: android.bluetooth.BluetoothDevice, statusCode: Int, newState: Int) {
            runOnUiThread {
                if (newState == BluetoothProfile.STATE_CONNECTED) {
                    activeDevice = device
                    receiver.resetConnection()
                    sysex.clear()
                    notificationsEnabled = false
                    log("CENTRAL_CONNECTED")
                    status.text = "Connected: ${device.address}"
                } else if (newState == BluetoothProfile.STATE_DISCONNECTED) {
                    activeDevice = null
                    receiver.resetConnection()
                    sysex.clear()
                    log("CENTRAL_DISCONNECTED")
                    status.text = if (advertising) "Advertising: FM1-BLE-PEER" else "Stopped"
                }
            }
        }

        override fun onCharacteristicWriteRequest(
            device: android.bluetooth.BluetoothDevice,
            requestId: Int,
            characteristic: BluetoothGattCharacteristic,
            preparedWrite: Boolean,
            responseNeeded: Boolean,
            offset: Int,
            value: ByteArray
        ) {
            if (characteristic.uuid != midiUuid || preparedWrite || offset != 0) {
                if (responseNeeded) gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_REQUEST_NOT_SUPPORTED, offset, null)
                return
            }
            if (responseNeeded) gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_SUCCESS, 0, null)
            runOnUiThread { handleBlePacket(value) }
        }

        override fun onDescriptorWriteRequest(
            device: android.bluetooth.BluetoothDevice,
            requestId: Int,
            descriptor: BluetoothGattDescriptor,
            preparedWrite: Boolean,
            responseNeeded: Boolean,
            offset: Int,
            value: ByteArray
        ) {
            if (descriptor.uuid == cccdUuid && value.size >= 2) {
                notificationsEnabled = value[0].toInt() == 1
                @Suppress("DEPRECATION")
                descriptor.value = value
                if (responseNeeded) gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_SUCCESS, 0, null)
                log("NOTIFICATIONS ${if (notificationsEnabled) "enabled" else "disabled"}")
            } else if (responseNeeded) {
                gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_REQUEST_NOT_SUPPORTED, offset, null)
            }
        }
    }

    private fun handleBlePacket(packet: ByteArray) {
        val decoded = try {
            bleMidiDecoder.decode(packet, sysex.isNotEmpty())
        } catch (e: IllegalArgumentException) {
            log("DROP BLE-MIDI packet: ${e.message}")
            return
        }

        for (b in decoded) {
            val value = b.toInt() and 0xFF
            // MIDI System Real-Time bytes are out-of-band: they may occur
            // inside SysEx but must never become part of the SysEx payload.
            if (value >= 0xF8) {
                log("REALTIME 0x${value.toString(16)}")
                continue
            }
            if (value == 0xF0) {
                if (sysex.isNotEmpty()) log("SYSEX_ABORT_RESTART")
                sysex.clear()
                sysex.add(b)
            } else if (sysex.isNotEmpty()) {
                if (value >= 0x80 && value != 0xF7) {
                    // Any non-realtime status other than F7 aborts SysEx.
                    log("SYSEX_ABORT status=0x${value.toString(16)}")
                    sysex.clear()
                } else {
                    // A v0.3 frame is at most 25 bytes including F0/F7.
                    // Bound the transport accumulator before appending untrusted input.
                    if (sysex.size >= 25) {
                        log("SYSEX_DROP frame exceeds 25-byte v0.3 limit")
                        sysex.clear()
                        continue
                    }
                    sysex.add(b)
                    if (value == 0xF7) {
                        val result = receiver.accept(sysex.toByteArray())
                        if (result != null) notifyCentral(encodeBleMidi(result))
                        sysex.clear()
                    }
                }
            } else if (value >= 0x80) {
                log("DROP MIDI status outside SysEx: 0x${value.toString(16)}")
            }
        }
    }

    private fun notifyCentral(packet: ByteArray) {
        if (!notificationsEnabled) {
            log("ACK/NACK not sent: central has not enabled notifications")
            return
        }
        val server = gatt ?: return
        val device = activeDevice ?: return
        val characteristic = midiCharacteristic ?: return
        if (Build.VERSION.SDK_INT >= 33) {
            server.notifyCharacteristicChanged(device, characteristic, false, packet)
        } else {
            @Suppress("DEPRECATION")
            characteristic.value = packet
            @Suppress("DEPRECATION")
            server.notifyCharacteristicChanged(device, characteristic, false)
        }
        log("NOTIFY bytes=${packet.size}")
    }

    private fun encodeBleMidi(sysexMessage: ByteArray): ByteArray {
        val ms = (android.os.SystemClock.elapsedRealtime() and 0x1FFF).toInt()
        val header = (0x80 or ((ms shr 7) and 0x3F)).toByte()
        val timestamp = (0x80 or (ms and 0x7F)).toByte()
        return byteArrayOf(header, timestamp) + sysexMessage
    }

    private fun stopPeer() {
        if (!hasBluetoothPermissions()) return
        try { advertiser?.stopAdvertising(advertiseCallback) } catch (_: Exception) {}
        gatt?.close()
        gatt = null
        activeDevice = null
        advertising = false
        notificationsEnabled = false
        status.text = "Stopped"
        toggle.text = "Start BLE-MIDI peripheral"
        log("Stopped")
    }

    private fun log(message: String) {
        val line = "${System.currentTimeMillis()} $message"
        logLines.addFirst(line)
        while (logLines.size > 80) logLines.removeLast()
        runOnUiThread { logView.text = logLines.joinToString("\n") }
    }

    private fun sha256(bytes: ByteArray): String =
        MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }

    override fun onDestroy() {
        stopPeer()
        super.onDestroy()
    }
}

```

## Current BLE-MIDI SysEx packet decoder

```kotlin
package org.fm1interop.blepeer

/**
 * BLE-MIDI 1.0 packet decoder for the SysEx-only Phase A peer.
 *
 * It strips packet headers/timestamps, preserves MIDI real-time bytes for the
 * common stream layer, and recognizes SysEx continuation packets (header then
 * data, with no timestamp). This class deliberately does not decode channel
 * voice/running-status MIDI.
 */
internal class BleMidiSysExPacketDecoder {
    fun decode(packet: ByteArray, sysexInProgress: Boolean): ByteArray {
        require(packet.size >= 2) { "BLE-MIDI packet is too short" }
        val header = packet[0].toInt() and 0xFF
        require((header and 0xC0) == 0x80) { "Invalid BLE-MIDI header/reserved bit" }

        var index = 1
        var inSysEx = sysexInProgress
        if (!sysexInProgress) {
            require(index + 1 < packet.size &&
                isHighBit(packet[index]) &&
                (packet[index + 1].toInt() and 0xFF) == 0xF0) {
                "Initial BLE-MIDI SysEx packet must contain timestamp followed by F0"
            }
            index++
        }

        val out = ArrayList<Byte>(packet.size)
        while (index < packet.size) {
            val value = packet[index].toInt() and 0xFF
            if (inSysEx && index + 1 < packet.size &&
                isHighBit(packet[index]) && isTimestampFollower(packet[index + 1])) {
                // Consume timestamp + its status as a pair. Advancing over
                // both is important when timestampLow itself is >= 0x78:
                // otherwise the following real-time status could be mistaken
                // for a timestamp before the next SysEx status.
                val follower = packet[index + 1]
                val followerValue = follower.toInt() and 0xFF
                out.add(follower)
                if (followerValue == 0xF7) inSysEx = false
                index += 2
                continue
            }
            out.add(packet[index])
            if (value == 0xF0) inSysEx = true
            else if (value == 0xF7) inSysEx = false
            else if (value in 0x80..0xF6) inSysEx = false
            index++
        }
        return out.toByteArray()
    }

    private fun isHighBit(value: Byte): Boolean = (value.toInt() and 0x80) != 0
    private fun isTimestampFollower(value: Byte): Boolean {
        val v = value.toInt() and 0xFF
        return v == 0xF7 || v in 0xF8..0xFF
    }
}

```

## Current BLE-MIDI packet decoder tests

```kotlin
package org.fm1interop.blepeer

import org.junit.Assert.*
import org.junit.Test

class BleMidiSysExPacketDecoderTest {
    private val decoder = BleMidiSysExPacketDecoder()

    @Test fun decodesSinglePacketAndStripsBothTimestamps() {
        val packet = bytes(0x80, 0x85, 0xF0, 0x7D, 0x03, 0x01, 0x01, 0x00, 0x01, 0x10, 0x85, 0xF7)
        assertArrayEquals(bytes(0xF0, 0x7D, 0x03, 0x01, 0x01, 0x00, 0x01, 0x10, 0xF7),
            decoder.decode(packet, false))
    }

    @Test fun decodesSysExContinuationWithoutInventingTimestamp() {
        val first = bytes(0x80, 0x85, 0xF0, 0x7D, 0x03, 0x01)
        val middle = bytes(0x80, 0x02, 0x03, 0x04, 0x05)
        val last = bytes(0x80, 0x06, 0x85, 0xF7)
        assertArrayEquals(bytes(0xF0, 0x7D, 0x03, 0x01), decoder.decode(first, false))
        assertArrayEquals(bytes(0x02, 0x03, 0x04, 0x05), decoder.decode(middle, true))
        assertArrayEquals(bytes(0x06, 0xF7), decoder.decode(last, true))
    }

    @Test fun stripsTimestampBeforeRealtimeInsideSysExAndPreservesRealtime() {
        val packet = bytes(0x80, 0x85, 0xF0, 0x01, 0x82, 0xF8, 0x02, 0x85, 0xF7)
        assertArrayEquals(bytes(0xF0, 0x01, 0xF8, 0x02, 0xF7), decoder.decode(packet, false))
    }

    @Test fun continuationMayBeginWithTimestampedRealtime() {
        val packet = bytes(0x80, 0x82, 0xF8, 0x03, 0x85, 0xF7)
        assertArrayEquals(bytes(0xF8, 0x03, 0xF7), decoder.decode(packet, true))
    }

    @Test fun continuationMayBeginWithRawData() {
        val packet = bytes(0x80, 0x01, 0x02, 0x03)
        assertArrayEquals(bytes(0x01, 0x02, 0x03), decoder.decode(packet, true))
    }

    @Test fun rejectsReservedHeaderBitAndMissingInitialTimestamp() {
        try {
            decoder.decode(bytes(0xC0, 0x80, 0xF0), false)
            fail("reserved header bit must be clear")
        } catch (_: IllegalArgumentException) {}
        try {
            decoder.decode(bytes(0x80, 0xF0), false)
            fail("initial timestamp is required")
        } catch (_: IllegalArgumentException) {}
    }


    @Test fun decodesMaximumV03FrameAsTwoTwentyByteAttPayloads() {
        val first = bytes(
            0x80, 0x85, 0xF0, 0x7D, 0x03, 0x01, 0x01, 0x00, 0x01, 0x00,
            0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0A
        )
        val second = bytes(0x80, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F, 0x28, 0x85, 0xF7)
        val expected = bytes(
            0xF0, 0x7D, 0x03, 0x01, 0x01, 0x00, 0x01, 0x00, 0x01, 0x02,
            0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B, 0x0C,
            0x0D, 0x0E, 0x0F, 0x28, 0xF7
        )
        assertEquals(20, first.size)
        assertArrayEquals(expected.copyOfRange(0, 18), decoder.decode(first, false))
        assertArrayEquals(expected.copyOfRange(18, expected.size), decoder.decode(second, true))
    }

    @Test fun highTimestampValuesDoNotEatRealtimeOrFollowingEox() {
        val packet = bytes(0x80, 0x85, 0xF0, 0x01, 0xF8, 0xF8, 0xF9, 0xF7)
        assertArrayEquals(bytes(0xF0, 0x01, 0xF8, 0xF7), decoder.decode(packet, false))
    }

    private fun bytes(vararg values: Int) = values.map { it.toByte() }.toByteArray()
}

```

## Current v0.3 receiver core and tests

```kotlin
package org.fm1interop.blepeer

/**
 * Transport-independent v0.3 DATA receiver core.
 * The caller supplies a monotonic clock and an application commit function.
 * Reassembly timeout is intentionally not invented; SPEC v0.3 leaves it open.
 */
internal class V03ReceiverCore(
    private val maxSize: Int = 2032,
    private val nowMs: () -> Long,
    private val commit: (ByteArray) -> Boolean
) {
    private data class CacheEntry(val id: Int, val data: ByteArray, val at: Long)
    private var activeId = -1
    private var total = 0
    private val parts = ArrayList<ByteArray>()
    private val cache = ArrayDeque<CacheEntry>()
    private var rejectedId = -1

    init { require(maxSize in 0..2032) }

    fun resetConnection() {
        activeId = -1
        total = 0
        parts.clear()
        cache.clear()
        rejectedId = -1
    }

    fun accept(frame: ByteArray): ByteArray? {
        fun nack(id: Int, reason: Int): ByteArray {
            rejectedId = id
            return makeFrame(3, id, 0, 1, byteArrayOf(reason.toByte()))
        }
        // Keep validation in the SPEC's defined order.
        if (frame.size < 9 || frame.size > 25 ||
            (frame[0].toInt() and 0xFF) != 0xF0 ||
            (frame.last().toInt() and 0xFF) != 0xF7) return null
        if ((frame[1].toInt() and 0xFF) != 0x7D) return null
        if ((frame[2].toInt() and 0xFF) != 3) return null
        val payloadLength = frame.size - 9
        if (payloadLength !in 0..16) return null
        val body = frame.sliceArray(2 until frame.size - 2).map { it.toInt() and 0xFF }
        if (body.any { it > 0x7F }) return null
        var check = 0x2A
        body.forEach { check = check xor it }
        if ((check and 0x7F) != (frame[frame.size - 2].toInt() and 0xFF)) return null
        val type = body[1]
        if (type !in 1..3) return null
        val id = body[2]
        val seq = body[3]
        val count = body[4]
        val payload = body.drop(5).map { it.toByte() }.toByteArray()
        if (type != 1) return null
        // Once a message has been rejected, suppress all its later fragments.
        // A fresh seq=0 explicitly starts a new attempt and clears the slot.
        if (seq == 0 && rejectedId == id) rejectedId = -1
        if (seq > 0 && rejectedId == id) return null
        if (count !in 1..127 || seq >= count) {
            if (activeId == id) { activeId = -1; total = 0; parts.clear() }
            return nack(id, 1)
        }
        if (activeId != -1 && activeId != id) return if (seq == 0) nack(id, 3) else null
        if (activeId == -1) {
            if (seq != 0) return nack(id, 2)
            if (count * 16 > maxSize) return nack(id, 6)
            activeId = id
            total = count
            parts.clear()
        }
        if (count != total) return null
        if (seq < parts.size) return null // identical and conflicting duplicates both preserve transfer
        if (seq > parts.size) {
            activeId = -1; total = 0; parts.clear()
            return nack(id, 2)
        }
        parts.add(payload)
        if (parts.size < total) return null

        val assembled = parts.fold(ByteArray(0)) { acc, part -> acc + part }
        activeId = -1; total = 0; parts.clear()
        val now = nowMs()
        while (cache.isNotEmpty() && now - cache.first().at >= 30_000L) cache.removeFirst()
        val hit = cache.firstOrNull { it.id == id }
        if (hit != null) {
            return if (hit.data.contentEquals(assembled)) makeFrame(2, id, 0, 1, byteArrayOf())
            else nack(id, 4)
        }
        if (!commit(assembled)) return nack(id, 7)
        cache.addLast(CacheEntry(id, assembled.copyOf(), now))
        while (cache.size > 8) cache.removeFirst()
        return makeFrame(2, id, 0, 1, byteArrayOf())
    }

    private fun makeFrame(type: Int, id: Int, seq: Int, total: Int, payload: ByteArray): ByteArray {
        val body = byteArrayOf(3, type.toByte(), id.toByte(), seq.toByte(), total.toByte()) + payload
        var check = 0x2A
        body.forEach { check = check xor (it.toInt() and 0xFF) }
        return byteArrayOf(0xF0.toByte(), 0x7D) + body + byteArrayOf((check and 0x7F).toByte(), 0xF7.toByte())
    }
}

```

```kotlin
package org.fm1interop.blepeer

import org.junit.Assert.*
import org.junit.Test

class V03ReceiverCoreTest {
    private var now = 0L
    private var commits = 0
    private var rejectCommit = false
    private val receiver = V03ReceiverCore(nowMs = { now }, commit = { commits++; !rejectCommit })

    private fun frame(type: Int, id: Int, seq: Int, total: Int, vararg payload: Int): ByteArray {
        val body = listOf(3, type, id, seq, total) + payload.toList()
        var x = 0x2A
        body.forEach { x = x xor it }
        return (listOf(0xF0, 0x7D) + body + listOf(x and 0x7F, 0xF7)).map { it.toByte() }.toByteArray()
    }
    private fun ack(id: Int) = frame(2, id, 0, 1)
    private fun nack(id: Int, reason: Int) = frame(3, id, 0, 1, reason)

    @Test fun singleFrameCommitsAndAcks() {
        assertArrayEquals(ack(1), receiver.accept(frame(1,1,0,1,0x10,0x20)))
        assertEquals(1, commits)
    }

    @Test fun multiFrameCommitsOnlyAfterLastFrame() {
        assertNull(receiver.accept(frame(1,1,0,2,0x10,0x20)))
        assertArrayEquals(ack(1), receiver.accept(frame(1,1,1,2,0x30,0x40)))
        assertEquals(1, commits)
    }

    @Test fun sameMessageWithinCacheIsReAckedWithoutSecondCommit() {
        val f = frame(1,1,0,1,0x10,0x20)
        assertArrayEquals(ack(1), receiver.accept(f))
        now = 1_000
        assertArrayEquals(ack(1), receiver.accept(f))
        assertEquals(1, commits)
    }

    @Test fun sameIdDifferentContentIsConflict() {
        assertArrayEquals(ack(1), receiver.accept(frame(1,1,0,1,0x10,0x20)))
        now = 1_000
        assertArrayEquals(nack(1,4), receiver.accept(frame(1,1,0,1,0x30,0x40)))
        assertEquals(1, commits)
    }

    @Test fun cacheExpiresAtThirtySeconds() {
        assertArrayEquals(ack(1), receiver.accept(frame(1,1,0,1,0x10,0x20)))
        now = 30_000
        assertArrayEquals(ack(1), receiver.accept(frame(1,1,0,1,0x30,0x40)))
        assertEquals(2, commits)
    }

    @Test fun busyDoesNotDestroyActiveTransfer() {
        assertNull(receiver.accept(frame(1,1,0,2,0x10)))
        assertArrayEquals(nack(2,3), receiver.accept(frame(1,2,0,1,0x20)))
        assertArrayEquals(ack(1), receiver.accept(frame(1,1,1,2,0x30)))
    }

    @Test fun sequenceGapNacksAndRejectsRemainder() {
        assertNull(receiver.accept(frame(1,1,0,3,0x10)))
        assertArrayEquals(nack(1,2), receiver.accept(frame(1,1,2,3,0x30)))
        assertNull(receiver.accept(frame(1,1,1,3,0x20)))
    }

    @Test fun conflictingDuplicatePreservesTransfer() {
        assertNull(receiver.accept(frame(1,1,0,2,0x10)))
        assertNull(receiver.accept(frame(1,1,0,2,0x11)))
        assertArrayEquals(ack(1), receiver.accept(frame(1,1,1,2,0x20)))
        assertEquals(1, commits)
    }

    @Test fun tooLargeIsRejectedBeforeReassembly() {
        val small = V03ReceiverCore(maxSize = 32, nowMs = { now }, commit = { commits++; true })
        assertArrayEquals(nack(1,6), small.accept(frame(1,1,0,3,0x10)))
        assertEquals(0, commits)
    }

    @Test fun applicationRejectIsNotCached() {
        rejectCommit = true
        assertArrayEquals(nack(1,7), receiver.accept(frame(1,1,0,1,0x10)))
        rejectCommit = false
        assertArrayEquals(ack(1), receiver.accept(frame(1,1,0,1,0x10)))
        assertEquals(2, commits)
    }

    @Test fun disconnectClearsCompletionCache() {
        val f = frame(1,1,0,1,0x10)
        assertArrayEquals(ack(1), receiver.accept(f))
        receiver.resetConnection()
        assertArrayEquals(ack(1), receiver.accept(f))
        assertEquals(2, commits)
    }

    @Test fun invalidEnvelopeAndChecksumAreDropped() {
        val f = frame(1,1,0,1,0x10)
        val bad = f.copyOf().also { it[it.lastIndex - 1] = 0 }
        assertNull(receiver.accept(bad))
        assertNull(receiver.accept(f.copyOfRange(0, 8)))
        assertEquals(0, commits)
    }

    @Test fun ninthCommitEvictsOldestCacheEntry() {
        for (id in 0..8) assertArrayEquals(ack(id), receiver.accept(frame(1,id,0,1,id)))
        now = 100
        assertArrayEquals(ack(0), receiver.accept(frame(1,0,0,1,0x55)))
        assertEquals(10, commits)
    }

    @Test fun invalidSequenceFieldsReturnInvalidFieldNack() {
        assertArrayEquals(nack(1,1), receiver.accept(frame(1,1,1,1,0x10)))
        assertNull(receiver.accept(frame(1,1,2,1,0x20)))
        assertEquals(0, commits)
    }

    @Test fun incomingAckAndNackAreNeverAnswered() {
        assertNull(receiver.accept(ack(1)))
        assertNull(receiver.accept(nack(1,2)))
        assertEquals(0, commits)
    }

}

```

## Review status

- BLE-MIDI 1.0 packet framing corrections are implemented and covered by JVM fixtures.
- Test suite now contains 23 tests: 15 receiver-core and 8 BLE packet decoder tests.
- The maximum 25-byte v0.3 frame is tested over two 20-byte ATT payloads.
- A separate CI run for this exact source head is pending; do not cite earlier CI as validation of this exact revision.
- Physical Android/Bluefy interoperability remains untested.