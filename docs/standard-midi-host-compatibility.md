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
| Windows native apps | USB-MIDI is supported by Windows MIDI stacks | BLE-MIDI availability is version- and installation-dependent. Microsoft documentation describes Bluetooth MIDI as a separately installed preview transport for the documented MIDI Services setup; do not state universal availability. | Browser Web MIDI support does not establish system BLE-MIDI routing | Record the exact Windows build, MIDI Services version, Bluetooth MIDI transport package/state, adapter and DAW. Re-check the current Microsoft release state before changing this status. |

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
                  DEVICE / PROJECT SIDE
       Instrument / UI / DSP event producers
                         |
                  project event mapping
                         |
                  central MIDI router
                  - port ownership
                  - channel filtering
                  - note ownership
                  - echo prevention
                  - disconnect / recovery
                         |
                  normalized MIDI events
                         |
                  TX transport adapters
                  - USB-MIDI encode
                  - BLE-MIDI encode
                         |
                         v
                    HOST / DAW

                    HOST / DAW
                         |
                         v
                  RX transport adapters
                  - USB-MIDI decode
                  - BLE-MIDI decode
                         |
                  normalized MIDI events
                         |
                  central MIDI router
                         |
                  project event consumers
       (instrument controls / UI / DSP / sequencer)
```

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

- Windows MIDI Services — [Bluetooth Low Energy MIDI Transport Architecture](https://microsoft.github.io/MIDI/kb/ble-midi-transport-architecture/): explicitly labels the BLE transport as preview code and describes the transport implementation. Availability remains dependent on the installed Windows MIDI Services components and system configuration.

Re-check these references when changing platform capability statements. Record the date and exact OS/browser/service version for any claim that depends on a rolling preview or browser implementation.
