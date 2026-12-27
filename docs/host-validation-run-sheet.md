# FM-1 MIDI host validation run sheet

**Status: Prepared procedure — no physical test results are recorded here.**  
**Purpose:** capture repeatable USB-MIDI 1.0 and BLE-MIDI 1.0 host interoperability evidence without changing firmware or project code.

Use one copy of this run sheet per host/transport/firmware combination. USB and BLE are separate campaigns. A pass in one direction does not imply a pass in the other direction.

## 1. Run identity

| Field | Value |
|---|---|
| Run ID | [assign unique ID] |
| Date/time and timezone | [record] |
| FM-1 hardware revision | [record / unknown] |
| FM-1 firmware version and build identity | [record exact values; do not infer V16 behavior from V14 source] |
| Host device/model | [record] |
| Host OS version/build | [record] |
| MIDI application/DAW and version | [record] |
| Browser and version, if applicable | [record] |
| Transport | USB-MIDI / BLE-MIDI |
| Cable, adapter or BLE adapter | [record] |
| MIDI input port name | [record exact name] |
| MIDI output port name | [record exact name] |
| Test harness/operator | [record] |
| Test commit/build ID | [record] |

Evidence label: PLATFORM-DOCUMENTED / SOURCE-REVIEWED / HOST-CI / PHYSICAL-TESTED / UNVERIFIED.

## 2. Preconditions and isolation

- [ ] No firmware flash, firmware update, merge, license change or unrelated repository modification is part of this test.
- [ ] Record the exact firmware version before testing.
- [ ] Close other applications that may claim the same MIDI endpoint.
- [ ] Disable unintended MIDI Thru/echo in the host and device; if intentional Thru is tested, record it separately.
- [ ] Select one explicit input port and one explicit output port. Do not rely on automatic port switching.
- [ ] Record the selected MIDI channel and any device-side channel filter.
- [ ] Capture a baseline with no notes held and no active SysEx transfer.
- [ ] Run USB and BLE independently; do not leave the other transport active as a hidden fallback.

## 3. USB-MIDI campaign

Record the USB endpoint and cable number(s) where visible. A USB-MIDI Event Packet is four octets: Cable Number/CIN followed by three MIDI bytes. Confirm the host exposes the intended input and output ports.

| Test ID | Action | Direction | Expected observation | Result |
|---|---|---|---|---|
| USB-01 | Enumerate, select and close the FM-1 MIDI ports | Both | Intended ports are visible and released cleanly | NOT RUN |
| USB-02 | Send 100 Note On/Off cycles | Device → host | Exactly one matching event pair per cycle; no stuck notes | NOT RUN |
| USB-03 | Send 100 Note On/Off cycles | Host → device | Exactly one matching event pair per cycle; no stuck notes | NOT RUN |
| USB-04 | Send velocity-zero Note On | Each direction | Receiver treats it as Note Off | NOT RUN |
| USB-05 | Send representative CC and Pitch Bend values | Each direction | Channel and values preserved or documented mapping applied | NOT RUN |
| USB-06 | Send Program Change | Each direction, if supported | Program and channel preserved; otherwise UNSUPPORTED | NOT RUN |
| USB-07 | Send Clock and Start/Continue/Stop | Each direction, if supported | Supported real-time messages remain ordered and are not misparsed | NOT RUN |
| USB-08 | Interleave two virtual cables if exposed | Both | Cable ownership and event routing remain isolated | NOT RUN |
| USB-09 | Disconnect while idle and while notes are held; reconnect | Both | No stale notes, duplicate events or inherited note ownership | NOT RUN |
| USB-10 | Observe input/output simultaneously | Both | No unintended echo or duplicate note generation | NOT RUN |

For every packet trace, record raw four-byte Event Packets if the test host exposes them. The fixture profile intentionally does not cover every USB CIN or raw CIN-F byte-stream mode.

## 4. BLE-MIDI campaign

BLE-MIDI 1.0 uses MIDI Service UUID `03B80E5A-EDE8-4B33-A751-6CE34EC4C700` and MIDI I/O Characteristic UUID `7772E5DB-3868-4112-A1A9-F2669D106BF3`. Record the actual discovered service/characteristic and GATT properties; do not infer successful MIDI interoperability from BLE pairing alone.

| BLE/GATT field | Observed value |
|---|---|
| Central/host role | [record] |
| Peripheral/FM-1 role | [record] |
| Service UUID | [record] |
| Characteristic UUID | [record] |
| Characteristic properties | [record read/write/notify/write-without-response] |
| Security/pairing state | [record] |
| Negotiated ATT MTU | [record exact value] |
| Maximum characteristic value | min(512, ATT MTU − 3) = [calculate and record] |
| Requested connection interval | [record; BLE-MIDI 1.0 accessory target is 15 ms or less] |
| Negotiated connection interval | [record actual value, if available; lower is preferred] |
| Notification subscription confirmed | YES / NO / NOT EXPOSED |

| Test ID | Action | Direction | Expected observation | Result |
|---|---|---|---|---|
| BLE-01 | Discover MIDI service and characteristic; perform the initial characteristic read; subscribe and open port | Both | Correct MIDI endpoint appears, initial read returns an empty payload, and notifications are active | NOT RUN |
| BLE-02 | Send 100 Note On/Off cycles | Device → host | Exactly one matching event pair per cycle; no stuck notes | NOT RUN |
| BLE-03 | Send 100 Note On/Off cycles | Host → device | Exactly one matching event pair per cycle; no stuck notes | NOT RUN |
| BLE-04 | Send multiple complete channel messages in one GATT value | Each direction | Events decoded in order with correct timestamps | NOT RUN |
| BLE-05 | Exercise timestamp-low rollover (127 → 0) | Each direction | Receiver reconstructs the next timestamp-high value correctly | NOT RUN |
| BLE-06 | Send a packet at the negotiated payload limit | Each direction | GATT value does not exceed min(512, ATT MTU − 3) | NOT RUN |
| BLE-07 | Attempt an oversized non-SysEx event batch | Sender-side harness | Batch is split only at complete MIDI-message boundaries or rejected; it is never fragmented as arbitrary event bytes | NOT RUN |
| BLE-08 | Send one-packet SysEx and fragmented SysEx | Each direction, if supported | F0 start, un-timestamped continuation and timestamped F7 EOX reassemble correctly | NOT RUN |
| BLE-09 | Interleave timestamped System Real-Time inside SysEx | Each direction, if supported | Real-Time event is separated; SysEx payload remains intact | NOT RUN |
| BLE-10 | Disconnect during an in-flight SysEx transfer | Both | Partial message is discarded; continuation cannot resume it | NOT RUN |
| BLE-11 | Reconnect and repeat event traffic | Both | Fresh route state; no stale notes or duplicate events | NOT RUN |
| BLE-12 | Observe input/output simultaneously | Both | No unintended echo or duplicate note generation | NOT RUN |

BLE-MIDI 1.0 allows SysEx, and only SysEx, to span multiple BLE packets. Every GATT value must fit the negotiated ATT payload limit. Timestamp values must be monotonic in the sender's clock domain and must not be future-dated. The fixture helpers can validate packet-local encoding rules, but they cannot prove the live sender clock remains monotonic across packets.

## 5. Host/application distinctions

- iOS native CoreMIDI application testing is a separate campaign from Safari. Safari does not expose a general Web MIDI API; do not mark a browser-only page as having direct MIDI host access.
- Android native MIDI API testing is separate from Chrome/Web MIDI or Web Bluetooth testing.
- macOS native CoreMIDI testing is separate from browser testing.
- Windows BLE-MIDI results must include the exact Windows build and MIDI Services/transport installation state.
- A successful device-to-host test does not prove host-to-device output routing. Mark each direction separately.

## 6. Repetition and measurements

- [ ] At least 100 Note On/Off cycles completed in each supported direction.
- [ ] At least 10 disconnect/reconnect cycles completed per transport.
- [ ] Test duration and event rate recorded.
- [ ] Raw event traces retained for failures and representative passes.
- [ ] Latency measurement method recorded; report median, p95, p99 and maximum where available.
- [ ] No universal latency pass threshold is assumed; use a separately approved project budget.
- [ ] Note loss, duplicates, reordering, stuck notes, port changes, disconnects and queue growth are recorded.

## 7. Result summary

| Area | Result |
|---|---|
| USB device → host | NOT RUN |
| USB host → device | NOT RUN |
| BLE device → host | NOT RUN |
| BLE host → device | NOT RUN |
| Disconnect/reconnect | NOT RUN |
| SysEx transport | NOT RUN |
| Timing/latency | NOT RUN |
| Overall evidence classification | UNVERIFIED |

Attach logs and traces, then replace NOT RUN only with PASS, FAIL, UNSUPPORTED or NOT RUN. Do not classify a capability as PASS unless that direction and message class were actually exercised.

## 8. Evidence boundary

This run sheet is a procedure, not a result. Completing it on one hardware/host/OS/application combination establishes evidence only for that named combination and firmware build. It does not establish universal USB-MIDI/BLE-MIDI conformance or compatibility with other FM-1 firmware versions, browsers, DAWs or operating systems.
