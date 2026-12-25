# PR #10 sender-side BLE-MIDI audit

**Date:** 24 December 2026  
**Audited PR:** [#10 — measurement tools](https://github.com/d5vnphr62h-lang/fm1-interop-specs/pull/10)  
**Audited head:** `52c4e7c8f3eb324130637e454844efa537dfb8a6`  
**Audit branch:** `claude/measure-tools`  
**Review location:** PR #12 documentation only  
**Status:** Static code audit; no edits to PR #10 and no physical BLE test.

## Scope

Reviewed `tools/measure/protocol.js`, `tools/measure/transport.js`, `tools/measure/index.html`, `tools/measure/receiver.html`, and the existing `tools/measure/test.mjs`.

The review focused on BLE packet sizing, BLE-MIDI packet framing, ordered writes, response handling, disconnect behaviour, and whether the measurement fields accurately describe the v0.3 cache-retention constraint.

## Findings

### F-01 — Invalid packet size can hang the sender (High)

**Location:** `tools/measure/protocol.js`, `bleEncode()`; UI input in `tools/measure/index.html`.

The packetizer does not validate `packetSize`. With a value of 1, the calculated `end` can equal `i`, so the loop does not advance. A value of 0 can move the index backwards. The HTML `min="5"` is not a runtime guard; JavaScript callers and programmatic/UI values still need validation.

**Required correction:** Reject non-integer values and values below the minimum before entering the loop. Add regression tests for 0, 1, 4, fractional, NaN and missing values. Ensure the UI reports an input error rather than hanging.

### F-02 — Packet size is not tied to ATT payload capacity (High)

**Location:** `tools/measure/transport.js`, `bleLink()`; `tools/measure/index.html`.

The configured `packetSize` is used directly as the maximum BLE-MIDI characteristic value length. A BLE characteristic write must fit the available ATT payload, which is negotiated ATT MTU minus 3 bytes. The browser code does not establish or record the negotiated MTU, and the UI has no upper bound or explicit warning. A user can select 64 (or a larger value) without evidence that the peer can accept it.

The default 20-byte value is a conservative setting for the common 23-byte ATT MTU case, not a measurement of the actual negotiated MTU.

**Required correction:** Until the browser exposes a trustworthy negotiated payload limit, keep the default at 20 and label the field as a manually selected maximum BLE-MIDI characteristic payload size in bytes. Validate a documented safe range, log the configured value, and mark the actual negotiated MTU as unavailable rather than inferring it. Do not claim that a configured value proves MTU negotiation.

### F-03 — Disconnect does not cancel an in-flight transfer (High)

**Location:** `tools/measure/index.html` disconnect handler and Sender construction; `tools/measure/protocol.js`, `Sender.transfer()`.

The disconnect handler sets the outer `stop` flag and clears `link`, but `stop` is only checked between complete transfers. A sender waiting for an ACK is not woken immediately; it waits for the response timeout and may enter a retry. The sender callback is `send: f => link.send(f)`, which dereferences the mutable outer `link` variable. If the user reconnects before the old transfer finishes, a retry can be sent through the new connection. If no reconnect occurs, it can throw because `link` is null.

**Required correction:** Capture the connection instance used to create the Sender, and give Sender a connection-abort path that rejects/settles the pending response wait immediately on disconnect. Prevent any retry from crossing into a new connection. Add tests for disconnect during a fragmented send, disconnect while awaiting ACK, and reconnect before the old transfer settles.

### F-04 — Cache-window metric is not a conservative upper bound (Medium)

**Location:** `tools/measure/protocol.js`, `Sender.transfer()`.

The comment says `retryWindowMs` is a conservative upper bound for the v0.3 30-second completion-cache rule. It is calculated as `done - firstSent`, where `firstSent` is recorded only after the first complete frame sequence has been sent/queued. The receiver can commit before the final write promise resolves, so this timestamp can be later than the actual commit. Subtracting it can understate the time since commit. The calculation is therefore not a conservative upper bound.

**Required correction:** Use a sender-side upper-bound origin no later than the first frame send begins (for example, the first-attempt start), and name the metric accordingly. Preserve the limitation that this is still an upper-bound proxy, not the receiver's actual commit timestamp. Add a deterministic test where the first send is delayed and a response arrives immediately after the final write.

### F-05 — Notification DataView bounds are ignored (Medium)

**Location:** `tools/measure/transport.js`, BLE notification handler.

The handler constructs `new Uint8Array(e.target.value.buffer)`, which uses the entire backing ArrayBuffer and ignores the DataView's `byteOffset` and `byteLength`. If the DataView is a view into a larger buffer, unrelated prefix/suffix bytes can be fed to the BLE decoder.

**Required correction:** Construct the byte view with the exact bounds: `new Uint8Array(value.buffer, value.byteOffset, value.byteLength)`. Add a test using a DataView with a non-zero offset and a shorter byte length.

### F-06 — BLE-MIDI receive framing is not validated at the sender transport boundary (Medium)

**Location:** `tools/measure/protocol.js`, `bleDecode()`; `tools/measure/transport.js`, BLE notification handler.

The decoder skips the first byte as if it were always a valid BLE-MIDI header. It does not check that bit 7 is set and reserved bit 6 is clear, and it does not reject malformed/empty packet values. This is weaker than the Android peer decoder, which validates the header. Invalid transport data can consequently be silently transformed into a MIDI byte stream.

**Required correction:** Validate each BLE-MIDI packet header before parsing its timestamp/data. Count and log malformed BLE packet headers separately from v0.3 frame errors. Add malformed-header and empty-packet tests.

### F-07 — Sender accepts malformed ACK/NACK frame shapes (Medium)

**Location:** `tools/measure/protocol.js`, `parse()` and `Sender.onMessage()`.

The generic parser checks framing, version, checksum, maximum frame length and known type, but does not validate response semantics. The sender accepts any parsed ACK matching the pending `msgId`, including an ACK with a non-empty payload or invalid `seq/total`. It also accepts a NACK without exactly one reason byte; the undefined reason is then treated as non-retryable. SPEC v0.3 requires ACK payload empty, and NACK payload exactly one reason byte, with `seq=0` and `total=1`.

**Required correction:** Validate ACK/NACK envelope fields and payload lengths before resolving the pending transfer. Invalid responses must be logged and ignored (or counted as protocol errors), not treated as successful ACKs. Add malformed ACK and NACK fixtures.

## Positive observations

- BLE-MIDI sender packet structure is consistent with the expected SysEx pattern: initial timestamp before F0, continuation packets with header followed by raw SysEx bytes, and timestamp before final F7.
- The BLE write loop awaits each `writeValueWithoutResponse()` call before issuing the next write, so the sender does not intentionally launch all fragments concurrently.
- The sender registers its response waiter before sending, which avoids missing a fast NACK that arrives during transmission.
- The test suite covers round-trip packetization at several configured packet sizes and frame payload lengths, but does not cover the failure cases listed above.
- The sender retransmits the whole message from seq 0, consistent with the v0.3 stop-and-wait contract.

## Required test additions before relying on sender-side evidence

1. Invalid packet-size input cannot hang or silently emit no packets.
2. BLE packet header validation, including reserved bit and empty values.
3. DataView offset/length preservation.
4. Disconnect during send and during ACK wait; no retry after disconnect and no transfer over a reconnected link.
5. Malformed ACK/NACK semantic validation.
6. Cache-window metric conservative-bound test.
7. Explicit logging of the configured BLE packet payload size and the fact that negotiated MTU is not exposed/measured.

## Disposition

**PR #10 remains unaudited for physical BLE interoperability.** The static review found issues that should be corrected in PR #10 before its sender can be treated as a dependable measurement instrument.

No files under `tools/measure/**` were changed. This report is documentation-only on PR #12's branch. No PR was merged, no firmware was touched, and no physical test is claimed.


---

## Follow-up against replacement baseline PR #13 — 25 December 2026

PR #13 (`consolidate/phase-a-measurement-metrics`, validated head `2f3a9f619bf3d88991e8a9c989b9908ca0b2674a`) is the functional successor to PR #10.

| Finding | Current status on PR #13 | Evidence |
|---|---|---|
| F-01 invalid packet size | **FIXED** | `bleEncode()` validates integer packet sizes 5..20; tests reject 0, 1, 4, 21, 64 and fractional values. |
| F-02 packet size / ATT capacity | **PARTIAL** | Conservative 20-byte cap enforced in UI and encoder. Web Bluetooth does not expose negotiated ATT MTU; no physical MTU measurement is available. |
| F-03 disconnect during transfer | **FIXED** | Sender captures the selected link per transfer; disconnect cancels pending ACK wait and does not retry on a new link. |
| F-04 retry-window metric | **FIXED** | Metric begins before the first send attempt and includes the full retry/backoff interval. |
| F-05 DataView bounds | **FIXED** | DataView byte offset/length preserved and covered by mock test. |
| F-06 BLE-MIDI header/timestamp parsing | **FIXED** | Header/reserved bits validated; full timestamp byte range decoded by following SysEx/real-time status; malformed packets rejected. |
| F-07 ACK/NACK semantic validation | **FIXED** | ACK must have empty payload; NACK exactly one defined reason; both seq=0,total=1. DATA sequence errors remain available to receiver logic for protocol NACK. |

Exact-head CI run [51832067721](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51832067721) passed JavaScript syntax and protocol/metrics/transport tests on head `2f3a9f619bf3d88991e8a9c989b9908ca0b2674a`. The test sweep now covers 1,296 combinations: 16 supported packet sizes (5..20), 9 timestamp values and 9 payload lengths through 2032 bytes.

**Remaining limitation:** F-02 is not fully closed until real negotiated MTU/connection behaviour is measured on hardware. Browser/mock tests are not physical BLE interoperability proof.

**Disposition:** PR #13 is the correct replacement baseline for PR #10. Keep PR #13 Draft until owner review. The Android peer is being moved to a clean branch based directly on PR #13; the historical PR #12 branch had diverged ancestry and should not be merged as-is.
