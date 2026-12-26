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
| iPhone / iPad, native CoreMIDI apps | Platform supports USB MIDI through compatible adapters/accessories | CoreMIDI supports BLE-MIDI; GarageBand documents Bluetooth MIDI device connection | Safari does not expose the Web MIDI API | Platform capability documented; FM-1 ↔ GarageBand end-to-end acceptance still required. Reverse/output routing must be tested per app. |
| iPhone / iPad, Safari web app | No general Web MIDI API path | Web Bluetooth is not a general BLE-MIDI host API in Safari | Web MIDI unavailable; do not infer MIDI access from microphone/audio permission | A browser-only FM Tune page cannot assume direct MIDI host access. A native CoreMIDI bridge or a supported companion host is a separate design option. |
| Android native app | Android MIDI API supports USB MIDI on compatible devices | Android MIDI API supports BLE MIDI | Browser APIs and permission behavior vary | Platform capability documented; exact DAW and FM-1 pairings remain unverified. |
| Android Chrome web app | Web MIDI availability depends on browser/device and secure context | Web Bluetooth GATT access is not equivalent to a system BLE-MIDI port | A web app using Web Bluetooth must implement the BLE-MIDI GATT profile; it cannot assume system MIDI routing | Treat as a distinct browser transport profile, not proof of native DAW compatibility. |
| macOS native apps | CoreMIDI supports USB MIDI | CoreMIDI supports BLE-MIDI | Browser support is separate from native CoreMIDI | Platform capability documented; FM-1 pairing and routing remain unverified. |
| Windows native apps | USB-MIDI is broadly supported by Windows MIDI stacks | BLE-MIDI availability depends on Windows MIDI Services, OS build, driver and application support | Browser Web MIDI support does not establish system BLE-MIDI routing | Validate exact Windows build, MIDI service, adapter and DAW; no universal BLE claim. |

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
- On disconnect, clear or safely reconcile held-note state and provide a deterministic panic/all-notes-off recovery.
- Do not silently switch a pending transfer or note stream to another transport after disconnect.
- Keep transport parsing outside audio/DSP real-time callbacks.
- Preserve event order within each MIDI stream; do not claim a global order across independent transports unless a synchronization contract exists.

This is an acceptance checklist, not a claim that any downstream project already implements these invariants.

## 4. Reusable transport architecture boundary

A future implementation may use the following logical layers:

```text
Instrument / UI / DSP event sources
              |
      project event mapping
              |
       central MIDI router
       - port ownership
       - channel filtering
       - note ownership
       - echo prevention
       - reconnect / panic
              |
       normalized MIDI events
              |
      transport adapters
       - USB-MIDI 1.0
       - BLE-MIDI 1.0
              |
       host / DAW / device
```

The generic contract should define:

- A normalized MIDI event representation independent of USB packet and BLE GATT framing.
- Explicit input and output port lifecycle states.
- Ordered delivery and bounded queues.
- Error/disconnect reporting and deterministic recovery.
- Optional capabilities, rather than assuming every device supports every MIDI message.
- Test vectors for transport decoding and event normalization.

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
3. Which iOS apps provide reliable bidirectional CoreMIDI routing for the FM-1, beyond GarageBand's documented Bluetooth MIDI connection flow?
4. Which Android DAWs expose BLE-MIDI and USB-MIDI ports to external devices on the target Android builds?
5. Which Windows MIDI stack/application combinations provide stable BLE-MIDI support?
6. What measured latency, jitter, reconnect and sustained-event rates are acceptable per transport profile?

These questions require exact platform documentation, source review, or physical tests; this design note does not answer them by assumption.
