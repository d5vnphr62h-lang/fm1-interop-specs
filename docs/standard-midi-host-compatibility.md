# Standard MIDI host interoperability and transport boundary

**Status: Design note — proposal only; not implemented or hardware-validated.**
**Scope: generic MIDI 1.0 host interoperability and transport architecture.**
**Not in scope: product DSP, instrument mappings, firmware implementation, or SysEx v0.3 semantics.**

## 1. Purpose

This note separates two interoperability problems that must not be conflated:

1. **Musical/control MIDI:** Note On/Off, Control Change, Program Change, Pitch Bend, channel pressure, and System Real-Time messages such as MIDI Clock and transport controls.
2. **Bulk/configuration transfer:** SysEx messages and the versioned DATA/ACK/NACK transaction described in the repository's `SPEC.md`.

A successful SysEx transfer does not prove that a device works as a general-purpose DAW MIDI controller or instrument. Conversely, successful Note/CC exchange does not prove SysEx framing, reassembly, or retry behavior.

This repository defines only generic transport and interoperability contracts. Device-specific event mapping, DSP behavior, UI, and firmware remain in their own repositories.

## 2. Compatibility matrix

The table distinguishes documented platform capability from a verified end-to-end FM-1/DAW pairing. No end-to-end FM-1 host pairing is claimed as tested by this document.

| Host/platform | USB-MIDI 1.0 | BLE-MIDI | Browser constraint | Current evidence / status |
|---|---|---|---|---|
| iPhone / iPad, native CoreMIDI apps | CoreMIDI supports compatible USB MIDI interfaces/adapters | CoreMIDI supports BLE-MIDI; GarageBand for iPhone documents connecting a compatible Bluetooth MIDI device to play/control Touch Instruments | Native app capability is separate from Safari browser capability | GarageBand documentation establishes a Bluetooth MIDI device → GarageBand use case. It does **not** establish general GarageBand MIDI output back to an external FM-1. Reverse direction and other DAW routing require app-specific testing. |
| iPhone / iPad, Safari web app | Safari does not expose a general Web MIDI path | Safari does not provide a native Web Bluetooth BLE-MIDI host API; Web Bluetooth GATT access must not be assumed | Web MIDI is unavailable in Safari. A normal web page cannot call CoreMIDI directly. | A browser-only FM Tune page cannot assume direct MIDI host access. CoreMIDI access requires a native app or native wrapper/companion with an explicitly implemented JavaScript↔native bridge; this is a separate architecture and permission boundary. |
| Android native app | Android MIDI API supports USB MIDI on compatible devices | Android MIDI API supports BLE MIDI | Native Android API access does not prove browser access | Platform capability documented; exact DAW and FM-1 pairings remain unverified. |
| Android Chrome web app | Web MIDI availability depends on browser/device, secure context and permissions | Web Bluetooth GATT access is not equivalent to a system BLE-MIDI port; a web app must implement the BLE-MIDI GATT profile if using that route | Browser APIs and permissions are a separate profile from Android's native MIDI service | Do not infer Chrome/browser MIDI capability from Android's native MIDI API documentation. Validate the exact browser/device combination independently. |
| macOS native apps | CoreMIDI supports USB MIDI | CoreMIDI supports BLE-MIDI | Browser support is separate from native CoreMIDI | Platform capability documented; FM-1 pairing and routing remain unverified. |
| Windows native apps | USB-MIDI is supported by Windows MIDI stacks | BLE-MIDI availability is version- and installation-dependent. Microsoft currently describes Bluetooth MIDI as a separately installed preview feature for Windows MIDI Services, not yet part of a consumer release; do not state universal availability. | Browser Web MIDI support does not establish system BLE-MIDI routing | Record the exact Windows build, MIDI Services version, Bluetooth MIDI transport package/state, adapter and DAW. Re-check the current Microsoft release state before changing this status. |

### Required caution for FM-1 firmware versions

The public M-VAVE `fm1_open` V14 source/README is a useful reference for an implementation that routes DIN, USB and BLE MIDI and exposes MIDI routing preferences. It is **not evidence that stock V16 firmware has the same implementation or behavior**. Record firmware version and build identity for every hardware result. Do not silently transfer V14 findings to V16.

## 3. Minimum standard-MIDI acceptance profile

A host compatibility test should exercise both directions independently.

### Device to host

- Note On and Note Off, including velocity-zero Note On handling.
- Control Change with representative continuous and switch controls.
- Pitch Bend with center and both extremes.
- Program Change where the device advertises it.
- Channel selection and filtering.
- System Real-Time: Clock, Start, Continue and Stop only where implemented.
- Disconnect/reconnect and recovery without stuck notes.

### Host to device

- Note On/Off and velocity-zero Note On handling.
- Control Change and Pitch Bend.
- Program Change only where the device explicitly supports it.
- MIDI Clock/transport only where the device explicitly supports it.
- Port selection, channel filtering, and explicit routing direction.
- No unintended echo loop or duplicate note generation.

### Routing invariants

- Define a single owner for each active Note On so that Note Off is routed to the same destination even if port selection changes.
- Prevent accidental input-to-output echo loops; distinguish intentional MIDI Thru from monitor feedback.
- On a disconnect, immediately clear local note ownership for the disconnected route and prevent stale Note Offs from being delivered to a newly selected endpoint.
- If an endpoint is still writable when a route is being shut down, attempt best-effort recovery (for example, sustain-off and All Notes Off / CC123 on the affected channels). Do not assume the recovery messages can reach an endpoint after it has disconnected, or that CC123 alone resolves every device's sustain/voice state.
- On reconnect, initialize a fresh route state and require explicit port re-selection or a documented deterministic rebind policy; do not inherit stale held-note ownership.
- Do not silently switch a pending transfer or note stream to another transport after disconnect.
- Keep transport parsing outside audio/DSP real-time callbacks.
- Preserve event order within each MIDI stream; do not claim a global order across independent transports unless a synchronization contract exists.

This is an acceptance checklist, not a claim that any downstream project already implements these invariants.

## 4. Reusable transport architecture boundary

A future implementation may use the following logical layers. RX and TX are shown separately to make the bidirectional path explicit. USB packet decoding and BLE-MIDI GATT framing are transport-adapter responsibilities; normalized MIDI event routing is a separate layer.

```text
 DEVICE / PROJECT SIDE                               HOST / DAW SIDE

 event producers                                      event producers
       |                                                    |
 project event mapping                              host MIDI output
       |                                                    |
 central MIDI router                                  host TX adapter
 - port / channel policy                              - USB-MIDI encode
 - note ownership                                     - BLE-MIDI encode
 - echo prevention                                          |
 - disconnect recovery                                      |
       |                                                    |
 normalized MIDI events                                      |
       |                                                    |
 device TX adapter  --------------------------------------> host RX adapter
 - USB-MIDI encode      DEVICE -> HOST direction           - USB-MIDI decode
 - BLE-MIDI encode                                          - BLE-MIDI decode
                                                               |
                                                               v
                                                        host event consumers


 device RX adapter  <-------------------------------------- host TX adapter
 - USB-MIDI decode       HOST -> DEVICE direction           - USB-MIDI encode
 - BLE-MIDI decode                                          - BLE-MIDI encode
       |                                                    ^
       v                                                    |
 normalized MIDI events                               host MIDI output
       |
 central MIDI router
       |
 project event consumers
 (instrument controls / UI / DSP / sequencer)
```

Each direction has its own TX and RX adapter at opposite endpoints. The transport adapters own USB-MIDI packet or BLE-MIDI GATT framing; the normalized event routers own project-independent event dispatch and routing policy. The host-side boxes are conceptual boundaries, not a requirement for a particular DAW implementation.

The generic contract should define:

- A normalized MIDI event representation independent of USB packet and BLE GATT framing.
- Separate transport framing encode/decode and normalized event routing responsibilities.
- Explicit input and output port lifecycle states.
- Ordered delivery and bounded queues.
- Error/disconnect reporting and deterministic recovery.
- Optional capabilities, rather than assuming every device supports every MIDI message.
- Test vectors for transport decoding, encoding and event normalization.

The router's musical semantics (patch selection, pitch correction controls, sampler key zones, synthesizer parameter mapping) remain project-owned and must not be standardized here without a separate proposal.

## 5. Keep musical MIDI separate from SysEx transfer

The standard MIDI event path and the repository's v0.3 SysEx transaction path share a physical MIDI transport, but they are different logical layers:

- USB-MIDI and BLE-MIDI adapters first decode their respective packet framing.
- Musical MIDI events are delivered to the normalized event/router layer.
- SysEx byte streams are delivered to the SysEx stream decoder and then the v0.3 frame/reassembly contract.
- Realtime bytes interleaved in SysEx are handled according to `SPEC.md`; they must not be mistaken for SysEx payload.
- Bulk transfer ACK/NACK does not acknowledge individual musical MIDI events.

A future shared endpoint also needs explicit protocol demultiplexing if project-specific SysEx protocols coexist. The generic v0.3 framing must not be substituted for a product-specific SysEx protocol.

## 6. Test plan and evidence labels

Use the following evidence labels in reports:

- **PLATFORM-DOCUMENTED:** capability stated by an official platform/API document.
- **SOURCE-REVIEWED:** behavior observed in a named source tree and exact revision.
- **HOST-CI:** automated tests passed on an exact commit; no physical transport claim.
- **PHYSICAL-TESTED:** real named devices, OS/firmware versions and transport used; include logs and repeat count.
- **UNVERIFIED:** not tested or evidence not available.

For every physical result, record:

| Field | Required value |
|---|---|
| Device | Exact model and hardware revision where known |
| Firmware | Exact version/build; distinguish V14 from V16 |
| Host | Exact phone/computer model |
| OS | Exact version/build |
| Application | DAW/app and version |
| Transport | USB-MIDI or BLE-MIDI; adapter where applicable |
| Direction | Device→host, host→device, or both |
| Events | Exact MIDI message classes exercised |
| Result | Pass/fail, duplicates, stuck notes, latency, disconnect behavior |
| Evidence | Logs, test recording, commit/build identifiers |

Do not convert a platform capability statement into a physical FM-1 compatibility claim.

### 6.1 Executable host-validation procedure

Run each transport as a separate test campaign. Do not combine USB-MIDI and BLE-MIDI results into one pass. For every supported platform/DAW pairing, first establish that the expected input and output ports are visible, then test each direction independently.

The following is a proposed reusable baseline, not a claim that the tests have been run:

| Test ID | Test | Direction | Pass condition |
|---|---|---|---|
| DISC-01 | Enumerate, select and close the MIDI input/output ports | Both | The intended ports are identifiable, selectable and released cleanly; unavailable directions are recorded as unsupported rather than passed. |
| MIDI-01 | Note On followed by matching Note Off | Each direction | Exactly one matching note lifecycle is observed at the intended endpoint; no stuck note remains. |
| MIDI-02 | Note On with velocity zero | Each direction | Receiver treats it as Note Off; no new sounding note is created. |
| MIDI-03 | Control Change, including one continuous and one switch-style controller | Each direction | Controller number, value and channel arrive unchanged, subject only to an explicitly documented mapping. |
| MIDI-04 | Pitch Bend at minimum, center and maximum | Each direction | Correct 14-bit values and channel are received; center is neutral. |
| MIDI-05 | Program Change | Each direction, if supported | Program number and channel arrive unchanged; otherwise capability is marked unsupported. |
| MIDI-06 | Clock and Start/Continue/Stop | Each direction, if supported | Supported real-time messages arrive in order without being misparsed as channel messages or SysEx payload. |
| ROUTE-01 | Enable routing and observe input/output simultaneously | Both | No unintended echo, duplicate note or feedback loop occurs. Intentional MIDI Thru is separately identified. |
| ROUTE-02 | Change the selected output while a note is held | Device→host and host→device | Note Off is delivered to the original Note On owner, or the old route is safely cleared; the new route does not inherit stale note ownership. |
| LINK-01 | Disconnect during idle and while notes are held | Both | Local route ownership is cleared deterministically; the application reports the disconnect and does not claim that panic messages reached an already disconnected endpoint. |
| LINK-02 | Reconnect and repeat note/control traffic | Both | A fresh route state is established; no stale notes or duplicate events appear. Port rebind behavior matches the documented policy. |
| LOAD-01 | Sustained event stream and repeated note cycles | Each direction | No unexplained loss, reordering within a stream, stuck notes or queue growth is observed; event rate and test duration are recorded. |
| TIME-01 | Measure one-way latency where timestamping permits, plus round-trip latency and jitter | Each direction / round trip | Raw samples and measurement method are retained. Report median, p95, p99 and maximum; do not apply a universal pass threshold until a project-specific latency budget is approved. |

For a repeatable baseline, run at least 100 Note On/Off cycles per direction and at least 10 disconnect/reconnect cycles per transport. These are proposed test counts for consistency, not platform guarantees or proof of long-duration reliability. Increase them for stress testing and record the actual counts.

For every row, attach the host/firmware identity fields above, the selected port names, test harness or operator procedure, expected versus observed event trace, and a clear PASS / FAIL / UNSUPPORTED / NOT RUN result. A test is not PASS when the relevant direction or capability was not exercised.

Do not set a cross-platform latency pass threshold from a single host or interface. Establish per-project budgets only after collecting measurements on the target hardware, OS, DAW and transport.

### 6.2 Logical MIDI 1.0 event vectors

The machine-readable baseline is [test-vectors/midi-1.0-event-vectors.json](../test-vectors/midi-1.0-event-vectors.json). It contains canonical MIDI byte-stream examples for Note On/Off, velocity-zero Note On, Control Change, Pitch Bend, Program Change, Channel Pressure and System Real-Time messages.

These are **logical MIDI bytes**, after USB-MIDI/BLE-MIDI transport decoding and before transport encoding. They are deliberately not USB-MIDI event packets or BLE-MIDI GATT packets. This keeps event semantics separate from transport framing and avoids implying that a vector proves a particular device supports the event.

The fixture file is proposed and not yet included in the repository's existing SysEx v0.3 catalogue validation. It must not be reported as parser-conformance or hardware evidence. The repository's separate catalogue validator checks unique IDs, byte ranges, channel-message lengths and decoded semantic fields. Its stream cases additionally exercise channel running status and System Real-Time interleaving: real-time bytes may occur between data bytes and do not cancel running status. System Common and SysEx statuses are outside this fixture profile and are rejected by this validator. These checks remain fixture-level logic, not production-parser conformance.

### 6.3 Transport-specific MIDI fixtures

The transport-level fixtures are in [test-vectors/midi-transport-vectors.json](../test-vectors/midi-transport-vectors.json). They are intentionally separate from the logical event fixtures in section 6.2.

**USB-MIDI 1.0 profile:** packets are fixed four-octet Event Packets. The first octet contains the Cable Number (high nibble) and Code Index Number (low nibble); the remaining three octets carry MIDI bytes. The fixture validator covers the channel-voice CINs used by this profile (8, 9, B, C, D, E), the declared one-byte System Real-Time subset via CIN F, and SysEx CIN 4 continuation with CIN 5/6/7 termination. SysEx reassembly is tracked independently per Cable Number. It validates CIN/status agreement, data-byte ranges, packet length, cable preservation and zero padding for two-byte channel messages. CIN F is deliberately restricted to the fixture's selected System Real-Time statuses with zero padding; the USB-MIDI specification also defines a raw single-byte mode for unparsed MIDI bytes, which this profile does not implement. A matching fixture-profile encoder is also tested by round-trip against the decoder. System Common and other non-profile CINs remain excluded. USB SysEx continuation fixtures cover one-packet, two-packet and three-packet messages, interleaved Real-Time, cable isolation and incomplete/invalid termination. BLE-MIDI SysEx fixtures separately cover timestamped start/EOX, un-timestamped continuation packets, two-/three-packet reassembly and timestamped Real-Time interleaving.

**BLE-MIDI 1.0 profile:** each GATT packet begins with a header byte (bit 7 set, reserved bit 6 clear, low six bits carrying timestamp-high). Each MIDI message is preceded by a timestamp byte (bit 7 set, low seven bits carrying timestamp-low). The decoder reconstructs the 13-bit millisecond timestamp. The matching fixture-profile encoder requires all messages in one packet to share the same six-bit timestamp-high field; a timestamp-high rollover therefore requires starting a new packet. It also checks each encoded event packet against the negotiated ATT MTU (characteristic value limit = min(512, ATT MTU minus 3)). Oversized channel/System event batches are rejected rather than fragmented: BLE-MIDI 1.0 permits multi-packet spanning for SysEx only, so callers must split event batches at complete MIDI-message boundaries. Within one packet, the timestamp header plus the protocol's single timestamp-low rollover can represent only the initial timestampHigh and its next increment; the encoder rejects larger timestampHigh jumps that would decode to a different time. The encoder validates ordering and representability within each packet only. A transport adapter/sender must maintain one monotonic 13-bit clock across packets and must not future-date timestamps; those clock-domain properties cannot be proven by this stateless fixture helper. This is a packet-encoding constraint, not an assertion that timestamps cannot roll over across packets. Channel Running Status is accepted within a packet and reset at packet boundary, matching the documented behavior of the Microsoft BLE-MIDI 1.0 codec; this is recorded as an implementation-profile rule, not presented as a new normative interpretation. The current fixtures cover complete channel-voice messages, optional Running Status timestamps, timestamp-low rollover (including 8191→0) and the declared System Real-Time subset. System Common, GATT discovery/MTU negotiation and sender/receiver clock-domain synchronization are explicitly outside this first fixture profile. The fixture helper `validate_ble_gatt_packet_size` checks each GATT value against the negotiated ATT MTU (maximum characteristic payload = min(512, ATT MTU minus 3 octets); accepted ATT MTU profile 23..517). The BLE packet decoder itself remains independent of GATT negotiation; the adapter must call this size check for each connection before decoding. A BLE disconnect or detected packet loss while SysEx is active aborts the in-flight message; the receiver must discard its partial buffer and parser state, must not resume from a later continuation packet, and may accept a new transfer only after a new timestamped F0 start. This is a specified recovery policy for a future stateful adapter, not a live disconnect handler in this fixture function.

USB and BLE fixtures are compared after transport decoding to verify that equivalent packets produce the same logical MIDI event. Encoder/decoder round-trip tests additionally cover multi-message BLE packets, timestamp boundaries, real-time events and the specified single timestamp-low rollover behavior. A separate schema-validated encoder golden-vector catalogue contains 11 exact-byte cases (4 USB-MIDI, 3 BLE-MIDI, 2 USB-SysEx and 2 BLE-SysEx), replayed by `scripts/validate_midi_transport_encoder_vectors.py`; these are fixture-profile expectations, not independent normative conformance vectors. This is a bounded fixture profile, not a claim of full USB-MIDI or BLE-MIDI conformance, production transport implementation, device enumeration, or physical testing. The profile intentionally keeps SysEx v0.3 framing separate; BLE-MIDI and USB-MIDI SysEx packetization only reassembles the underlying MIDI SysEx byte stream and does not interpret any project-specific payload protocol.

Primary references:
- USB-IF, [USB Device Class Definition for MIDI Devices, Release 1.0](https://www.usb.org/sites/default/files/midi10.pdf), section 4 (32-bit Event Packets, Cable Number, CIN and packet examples).
- MIDI Association, [MIDI over Bluetooth Low Energy (BLE-MIDI)](https://midi.org/midi-over-bluetooth-low-energy-ble-midi), BLE-MIDI 1.0 specification.
- Microsoft, [Bluetooth Low Energy MIDI Transport Architecture](https://microsoft.github.io/MIDI/kb/ble-midi-transport-architecture/), implementation notes including packet timestamp and Running Status behavior.

## 7. Project boundaries

- **FM Tune / FM1UNE:** owns vocal pitch/DSP behavior, its UI, project-specific CC/note mapping, and any native iOS/CoreMIDI bridge implementation.
- **Moog Modeler 55:** owns synthesizer engine, patch/parameter mapping, and product-specific routing behavior.
- **Roland S-760 × FM-1:** owns sampler hierarchy, sample/patch behavior, and sampler-specific MIDI semantics.
- **fm1-interop-specs:** owns generic transport contracts, versioned protocol specifications, reusable generic test vectors, and evidence terminology only.

This note creates no code dependency and authorizes no changes in those downstream repositories.

## 8. Open questions

1. Which exact stock FM-1 firmware versions expose USB-MIDI and BLE-MIDI input/output, and with what routing defaults?
2. Can stock V16 be validated independently of the public V14 reference source?
3. Which iOS apps provide reliable bidirectional CoreMIDI routing for the FM-1, beyond GarageBand's documented Bluetooth MIDI device-to-app connection flow?
4. Which Android DAWs expose BLE-MIDI and USB-MIDI ports to external devices on the target Android builds?
5. Which Windows MIDI Services and Bluetooth MIDI transport package versions provide stable BLE-MIDI support?
6. What measured latency, jitter, reconnect and sustained-event rates are acceptable per transport profile?

These questions require exact platform documentation, source review, or physical tests; this design note does not answer them by assumption.


## 9. Platform references

The following primary or maintained references support the platform-capability statements above. Reviewed on **2026-12-26**. These sources document APIs and platform behavior; they do not establish an end-to-end FM-1/DAW hardware result.

### Apple platforms

- Apple Developer Documentation — [Core MIDI](https://developer.apple.com/documentation/CoreMIDI): native MIDI device communication and framework overview.
- Apple Developer Documentation — [MIDI Bluetooth](https://developer.apple.com/documentation/coremidi/midi-bluetooth): Core MIDI support for Bluetooth LE MIDI peripherals on supported Apple OS versions.
- Apple Support — [Use a Bluetooth MIDI device with GarageBand for iPhone](https://support.apple.com/en-mt/guide/garageband-iphone/chse356a0321/ios): documents connecting a compatible Bluetooth MIDI device to play and control GarageBand Touch Instruments. It does not document general GarageBand MIDI output to an external device.

### Web platform

- MDN — [Web MIDI API](https://developer.mozilla.org/en-US/docs/Web/API/Web_MIDI_API): API purpose, secure-context requirement, permission model and browser compatibility information.
- Web Platform DX — [Web MIDI feature status](https://web-platform-dx.github.io/web-features-explorer/features/web-midi/): maintained browser-support summary; Safari and Safari on iOS are listed as unsupported. Treat this as a browser-support reference, not a normative API specification.
- W3C — [Web MIDI API](https://www.w3.org/TR/webmidi/): API specification and current publication status.

### Android

- Android Developers — [MIDI API package](https://developer.android.com/reference/android/media/midi/package-summary): native Android MIDI API. This reference supports claims about Android native applications only; it is not evidence of equivalent Chrome/web-page access.

### Windows

- Windows MIDI Services — [Bluetooth Low Energy MIDI Transport Architecture](https://microsoft.github.io/MIDI/kb/ble-midi-transport-architecture/): explicitly labels the BLE transport as preview code and describes the transport implementation.
- Windows MIDI Services — [Windows MIDI Bluetooth Setup](https://microsoft.github.io/MIDI/tools/midibluetoothsetup/): describes the separate Bluetooth MIDI setup component and explicitly states that it is not yet part of a consumer release.

Availability remains dependent on the installed Windows MIDI Services components and system configuration; record the exact installed package/version and do not infer availability from the Windows version alone.

Re-check these references when changing platform capability statements. Record the date and exact OS/browser/service version for any claim that depends on a rolling preview or browser implementation.
