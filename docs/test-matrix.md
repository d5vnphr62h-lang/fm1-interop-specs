# Test and acceptance matrix

**Status: Proposal — Not Implemented / Not Hardware-Validated**

## Validation layers

| Stage | What it establishes | What it does not establish |
|---|---|---|
| JSON parse | Fixture file is syntactically valid JSON | Schema or protocol correctness |
| JSON Schema | Declared structure, types, patterns, required/forbidden fields | Checksum, 7-bit semantics, parser behavior |
| Catalogue semantic checks | Checks implemented in fixture validator | Production parser/reassembler conformance |
| Parser unit tests | Behavior of a specific parser build against fixtures | Transport or hardware behavior |
| Reassembly tests | Stateful session, ordering, duplicate, timeout behavior | Physical transport performance |
| Hardware acceptance | Measured behavior on named device/firmware/transport combinations | Untested devices or profiles |

## Core fixtures

- TV-01: valid first frame; accepted, incomplete.
- TV-02: checksum mismatch; reject.
- TV-03: invalid 8-bit payload; reject without masking.
- TV-04: first received sequence is 1; stateful reassembly rejection.
- TV-05: 17-byte payload exceeds 16-byte standard profile; parser/length rejection.
- TV-06: total is zero; protocol rejection.
- TV-07: total conflicts with existing session; preserve session.
- TV-08: duplicate sequence with conflicting payload; preserve existing payload.
- TV-09: identical duplicate; idempotently ignore without second store.
- TV-10: single-frame message; accepted and complete.
- TV-11: final frame of a two-frame message; accepted and complete.
- TV-12: seq is not below total; protocol rejection.

TV-03 feeds a raw buffer to the frame parser. A conforming stream decoder would abort the SysEx at byte 0x80 first. Stream decoding is covered separately by SD-01 to SD-08 in `test-vectors/v0.2-stream-vectors.json`, including interleaved real-time bytes.

TV-04, TV-07 through TV-09 and TV-11 require explicit initial session state. TV-05, TV-06 and TV-12 are stateless parser/length checks.

## TV-05 byte accounting

TV-05 is 24 total bytes: F0(1) + 7D(1) + msg_id/seq/total(3) + payload(17) + checksum(1) + F7(1). The payload is 17 bytes, exceeding the standard 16-byte limit. The supplied XOR checksum is 0x03.

## CI scope

The proposed schema/catalogue workflow should parse JSON, validate Draft 2020-12 structure, run catalogue semantic checks for checksum/7-bit/sequence/length expectations, and check required stateful preconditions.

It must not claim to execute a production parser or firmware. Hardware tests remain separate until a safe, reproducible harness is explicitly designed.

## v0.3 scenarios

V3-01 to V3-22 in `test-vectors/v0.3-vectors.json` cover the v0.3 header, ACK/NACK and retransmission. `at_ms` is simulated time; a `timeout` step stands for the unset reassembly timeout. Not covered: frames arriving while the application is still committing, and stream decoding of v0.3 frames (the byte-stream rules are unchanged from SD-01 to SD-08).
