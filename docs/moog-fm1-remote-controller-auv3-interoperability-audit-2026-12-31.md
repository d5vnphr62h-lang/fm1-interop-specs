# Moog Modeler 55 — FM-1 Remote Controller and Audio Unit Interoperability Audit

**Audit date:** 2026-12-31  
**Scope priority:** Moog Modeler 55 is the first pilot project for the central interoperability work.  
**Status:** Source-reviewed architecture and repository evidence; no physical FM-1 or GarageBand acceptance is claimed.

## 1. Purpose and boundary

This document consolidates reusable interoperability findings while keeping Moog-specific implementation work in the Moog repository.

Interspecs owns:
- transport-independent terminology and evidence rules;
- distinctions between stock FM-1 MIDI, RemoteFM1 panel protocol, Web MIDI, CoreMIDI and AUv3;
- test classifications and cross-project acceptance criteria;
- explicit limits on what source review, fixtures and CI can prove.

Moog owns:
- its WebPlayer adapter and UI;
- M55 patch, module, DSP and firmware integration;
- project-specific RemoteFM1 mapping;
- project CI and hardware acceptance.

This document does not create a shared runtime dependency, move product tests, or authorize a firmware change, merge, flash, release or licence change.

## 2. Source-reviewed findings

### 2.1 Moog repository

The following work exists in the Moog repository and must be treated according to its individual branch/PR state, not as one integrated feature:

- PR #74: universal FM-1 control architecture and RemoteFM1 / AUv3 feasibility work.
- PR #75: follow-up protocol/channel corrections.
- PR #143: selective RemoteFM1 protocol port.
- PR #144: RemoteFM1 runtime adapter.
- PR #145: production opt-in integration, Draft/HOLD.
- PR #195: WebPlayer expansion and editor work, Draft; its declared scope excludes firmware source changes, deployment and flashing.

The Moog WebPlayer work is not proof of a working M55 `.rfm1` core. The protocol adapter, runtime integration, core glue, audio path, host exposure and hardware acceptance are separate gates.

### 2.2 External RemoteFM1 iOS reference implementation

The public source tree at [Quixotic7/RemoteFM1IOS](https://github.com/Quixotic7/RemoteFM1IOS) contains two Audio Unit component registrations:
- an AUv3 instrument (`aumu`, subtype `Rfm1`);
- an AUv3 music effect (`aumf`, subtype `Rfm1`) described as “RemoteFM1 (audio in)”.

Relevant source:
- [AU/Info.plist](https://github.com/Quixotic7/RemoteFM1IOS/blob/main/AU/Info.plist)
- [Shared.swift](https://github.com/Quixotic7/RemoteFM1IOS/blob/main/RFMKit/Sources/RFMKit/AUv3/Shared.swift)
- [RFMAudioUnit.swift](https://github.com/Quixotic7/RemoteFM1IOS/blob/main/RFMKit/Sources/RFMKit/AUv3/RFMAudioUnit.swift)
- [AudioInTests.swift](https://github.com/Quixotic7/RemoteFM1IOS/blob/main/RFMKit/Tests/RFMKitTests/AudioInTests.swift)
- [PLAN.md, live audio input section](https://github.com/Quixotic7/RemoteFM1IOS/blob/main/PLAN.md)

The inspected implementation defines a stereo input bus for the effect variant and feeds audio into the RemoteFM1 engine input path. Its tests exercise a fixture cart, float input resampling and the effect component's input-bus shape.

This is source/test evidence about the RemoteFM1 implementation. It does **not** establish that M55 or FM Tune firmware already implements the required `ain1` contract, that a particular iOS host accepts the component, or that GarageBand routing and latency are acceptable on a physical device.

### 2.3 Important distinction: instrument vs effect

An AUv3 instrument and an AUv3 effect are different host roles:
- instrument: MIDI/control input and generated audio output;
- effect: host-routed audio input, processing, and audio output.

The existence of the RemoteFM1 effect component creates a plausible reuse route for an audio-processing firmware. It does not automatically make a Moog synthesizer an effect, nor does it provide the M55 core glue or M55 audio-input DSP.

## 3. Shared interoperability model

The following layers must remain distinct:

1. **Physical FM-1 controls:** keys, buttons, encoders, display and LEDs.
2. **Transport:** USB-MIDI 1.0 or BLE-MIDI; transport-specific framing and connection lifecycle.
3. **Panel protocol:** RemoteFM1 messages and state synchronization, only when compatible RemoteFM1 firmware is installed.
4. **Application adapter:** project-specific mapping from panel events to M55 actions.
5. **Engine/control model:** M55 parameters, patch selection, module navigation and sequencer semantics.
6. **Audio:** independent audio render/input path; MIDI transport is not an audio transport.
7. **Host integration:** WebPlayer, native iOS host, AUv3 instrument or AUv3 effect.

No layer should infer semantic meaning from raw MIDI port discovery alone. Stock FM-1 MIDI, RemoteFM1 and project-specific CC mappings must be explicitly identified and selected.

## 4. Evidence classes

Use these labels consistently:
- **SOURCE-REVIEWED:** code or documentation inspected; no runtime claim.
- **FIXTURE-TESTED:** synthetic fixtures pass; no production transport or hardware claim.
- **HOST-CI-PROVEN:** exact project commit passes named host CI.
- **TARGET-BUILD-PROVEN:** exact project commit produces the target package; no physical runtime claim.
- **DEVICE-TESTED:** test performed on identified physical hardware and recorded with exact build identity.
- **HOST-ACCEPTED:** tested in the named host application and version on physical device.
- **OPEN / NOT RUN:** evidence absent, incomplete or not reproducible.

Evidence must be attached to exact commit/build identity. Evidence from a base commit does not automatically propagate to later commits.

## 5. Moog pilot — current findings and gates

| Item | Current classification | Next evidence required |
|---|---|---|
| WebPlayer FM1LINK adapter | Source/CI evidence is PR- and commit-specific | Verify current PR #195 branch integration and exact CI |
| RemoteFM1 panel decoder/runtime | Work exists in PRs #143–#145 | Confirm exact branch ancestry, no duplicated port owner, tests on current base |
| M55 `.rfm1` core | Not established by WebPlayer PR | Build actual M55 core package and inspect manifest/ABI |
| FM-1 physical panel control | Not hardware-accepted | Capture input/output traces on identified FM-1 firmware |
| AUv3 instrument | External RemoteFM1 component exists | Verify host discovery, MIDI, audio and state restoration on device |
| AUv3 effect / audio input | External component and source tests exist | Build a known `ain1` core and route a real host track through it |
| GarageBand | Not accepted | Record iOS/GarageBand versions, routing, latency, interruption and recovery results |

### Moog-specific acceptance checklist

- [ ] Confirm the exact RemoteFM1 firmware identity and compatibility.
- [ ] Verify USB and BLE transport separately; do not infer failover.
- [ ] Verify one owner for MIDI input and output in the WebPlayer.
- [ ] Verify Note On/Off ownership, disconnect cleanup and state resynchronization.
- [ ] Verify panel buttons and encoder semantics against the selected firmware profile.
- [ ] Build and inspect M55 `.rfm1` package and its declared capabilities.
- [ ] Measure WASM/core CPU use and audio underruns under sustained operation.
- [ ] Test AUv3 instrument and effect as separate host roles.
- [ ] Verify GarageBand routing on a physical iPhone/iPad.
- [ ] Record exact build SHA-256 and device/host versions.
- [ ] Keep flashing, deployment and licence decisions behind separate owner approval.

## 6. Relationship to the current Interspecs protocol proposal

The Interspecs `SPEC.md` v0.3 is a proposed SysEx framing/reassembly contract. It is not the RemoteFM1 panel protocol, not stock FM-1 MIDI, and not an audio protocol. Its experimental manufacturer ID and unvalidated status must remain explicit.

Do not retrofit the v0.3 framing proposal into the RemoteFM1 adapter merely because both use MIDI SysEx. Any future bridge requires a separately specified adapter and compatibility tests.

## 7. Project-specific vs reusable ownership

| Finding | Home |
|---|---|
| Evidence labels, exact-commit rules and host/device acceptance model | Interspecs |
| General separation of transport, panel protocol, control mapping and audio | Interspecs |
| M55 event-to-module/patch/encoder mapping | Moog |
| M55 core glue, DSP and firmware capabilities | Moog |
| M55 WebPlayer implementation and UI | Moog |
| FM Tune `ain1` implementation and DSP | FM1UNE |
| Roland sampler-specific control mapping | Roland |

## 8. Audit conclusion

Moog is the first project to receive focused integration attention. Existing work should be reused selectively rather than reimplemented, but no open PR is treated as merged functionality.

The strongest newly confirmed reuse candidate is the RemoteFM1 iOS AUv3 effect component with a stereo input bus. This is a useful external integration target, not proof of M55 compatibility.

The next Moog work should reconcile the existing RemoteFM1 PRs with the current WebPlayer branch, identify the minimal missing adapter/core-glue work, and turn the open gates above into exact-commit tests. No firmware source change, merge, flash, release or licence modification is authorized by this audit.


## 9. Follow-up reconciliation: RemoteFM1 protocol and Moog PR lineage (31 Dec 2026)

A deeper source/PR review refines the earlier inventory:

- PR #143 and #144 remain separate open drafts for the RemoteFM1 protocol and runtime adapter.
- PR #145 is the production opt-in candidate. PR #147 was merged into the #145 integration branch (not into `main`) to fix duplicate MIDI ownership, handshake timeout, status feedback and standalone/service-worker packaging.
- PR #195 is a separate WebPlayer expansion/editor branch and does not contain the RemoteFM1 runtime modules. Treat the two branches as parallel work, not as one integrated product state.
- The RemoteFM1 implementation in Moog is an early protocol-v2 subset. The upstream protocol evolves additively: current documentation includes TOUCH/velocity/pressure and other later capabilities beyond the basic session/panel map. Adapters must inspect HELLO_R capabilities and explicitly declare supported subsets.
- RemoteFM1's panel MIDI is custom-firmware behavior, not stock FM-1 V16 behavior. The physical-device evidence in Moog records that the tested unit remained on V16 and that no RemoteFM1 firmware was installed. Raw MIDI learn/capture is the correct independent stock-firmware investigation.

### Reusable InterSpecs rules reinforced by this audit

1. Track PR state and branch ancestry separately: a fix merged into a feature branch is not a merge to the default branch.
2. Treat protocol versions as capability sets, not just a single version number; test older/newer optional fields and fail safely on unsupported capabilities.
3. Assign one owner to each physical MIDI input/output port. If two MIDIAccess objects expose the same physical device, ownership and handler restoration must be tested by port identity, not object identity alone.
4. Keep control MIDI, display feedback, and audio transport as separate interfaces with separate acceptance evidence.
5. Distinguish source/fixture/host-CI/target-build/device/host acceptance. Browser-mocked tests cannot establish physical USB/BLE, iOS Web MIDI, AUv3 or GarageBand behavior.
6. Keep AUv3 instrument and AUv3 effect roles separate. An effect needs a host audio-input bus and a compatible processing core; MIDI panel control alone is insufficient.

These are cross-project contracts. The actual RemoteFM1 parser, M55 event mapping, WebPlayer UI, M55 core glue and patch/firmware changes remain owned by the Moog repository.


## 10. Additional Moog finding: native firmware MIDI profile is a third protocol domain

Source review of the current Moog integration branch distinguishes three independent profiles:

1. Stock FM-1 V16: ordinary MIDI; panel messages must be observed/captured and must not be inferred from RemoteFM1.
2. RemoteFM1 custom firmware: keys on channel 16, buttons on channel 15, relative encoders CC16–22, MASTER CC7/39, plus a separate SysEx session/display protocol.
3. Native M55 firmware panel subset: buttons on channel 15, encoders CC16–22 and MASTER CC7/39, but musical keys remain channel 1. Its control-input path uses notes on channels 1–14 and absolute CC40–54 on channel 16; channel 15 is ignored as an echo guard.

The native M55 profile is therefore a project-specific partial mapping, not a conforming RemoteFM1 panel implementation. Similar button/encoder/MASTER shapes are insufficient to establish profile equivalence. A cross-project profile contract must include key-channel semantics, control direction, relative/absolute encoding, SysEx/session support, and echo/ownership rules.

The current Moog firmware routing document also distinguishes design contracts from implemented slices: source ownership and RESYNC authority are documented, while a complete central cross-platform router and RemoteFM1 SysEx/TILES support are not claimed. Preserve that evidence boundary in downstream audits.
