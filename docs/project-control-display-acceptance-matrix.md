# Project-specific control and display acceptance matrix

**Status:** Proposed acceptance contract; not executed as a new campaign.
**Date:** 2026-12-27.
**Parent:** PR #19, branch `draft/central-validation-hub`.
**Purpose:** Turn catalogue methods `CONTROL-001` and `UI-002` into reviewable project-owned acceptance criteria without creating a universal FM-1 mapping or shared UI implementation.

## 1. Evidence model

For every feature, record these edges independently:

1. **Discovery:** the page, mode or feature can be reached.
2. **Control:** a named physical encoder/button or external MIDI event resolves to a named parameter/action.
3. **State:** the intended canonical parameter/object state changes by the expected amount.
4. **DSP/runtime:** the changed state reaches the relevant engine/runtime path.
5. **Feedback:** the display shows the active parameter and updated value.
6. **Output:** where applicable, the resulting audio/MIDI behavior changes as specified.

A visible page proves only discovery. A changing number proves state/feedback, not DSP or audible output. A compiled module or passing engine unit test proves neither control exposure nor physical operation. Every record must identify the exact project commit, firmware/package identity where applicable, test environment, direction, expected result and observed result.

## 2. CONTROL-001 — shared method, project-owned contracts

Run the following as separate test paths; do not combine physical encoder input with external MIDI input in one pass.

| Stage | Required assertion |
|---|---|
| Input identity | Record source (physical encoder, button, USB MIDI, BLE MIDI, WebPlayer control), transport, port, firmware/profile and channel. |
| Decode/normalize | Decode exact event type and relative/absolute semantics; preserve sign, range, resolution and detent count. |
| Resolve | Resolve the event to exactly one named parameter/action in the current page/context. |
| State mutation | Assert the intended canonical state changes and unrelated parameters remain unchanged. |
| Runtime handoff | Assert the changed state is consumed by the correct DSP/runtime path at the documented boundary. |
| Feedback | Assert the screen/WebPlayer reports the same selected parameter and value after the event. |
| Output | For audible features, compare a deterministic output/measurement or perform a separately identified physical listening test. |
| Safety | Assert unmapped inputs are ignored safely, no unintended echo occurs, and no stale parameter ownership survives page/mode changes. |

### 2.1 Moog Modeler 55

**Source baseline:** PR #150 candidate source HEAD `373528928e3bdb6e2ca0eb0918e711fe61a0dc7f`.
**Package identity:** `m55pocket.fwsc`, SHA-256 `a9fad1149838d81b1d14a9e0f40fc93690bd1685371899603f11ad0e60ebb5d9`. The owner confirms this is the package installed for the reported device observations.
**Owner-reported hardware observation (2026-12-27):** firmware pages/functions can be reached and are visibly shown, but the parameters cannot be changed through the rotary encoders as they can in the WebPlayer; the observed functions do not produce the expected audible parameter changes. Treat this as a reported physical failure for this package identity, not as a generalized claim about other builds.

Required checks:

- **M55-CONTROL-PHYS-01 — encoder gate:** on a patch page, record EDIT LOCKED/ENABLED state. With EDIT disabled, verify whether K1–K4 are intentionally inactive and whether the UI makes that state unambiguous. With EDIT enabled, each encoder must change only its displayed parameter by the documented amount.
- **M55-CONTROL-PHYS-02 — page/context resolution:** visit each exposed ENV/LFO/GLO/FX page; record the four parameter labels, initial values, encoder assignment and resulting values. Verify that changing page cannot leave a stale or hidden parameter target.
- **M55-CONTROL-MIDI-01 — inbound fixed map:** independently inject channel-16 absolute CC40–54 values and verify exact parameter/value mapping, state update and feedback. Confirm channel-15 panel messages, unrelated channels and unknown CCs do not mutate synth parameters.
- **M55-CONTROL-MIDI-02 — external controller mismatch:** capture the actual controller's raw status/channel/CC/value stream. Do not expect arbitrary channel-1 CCs to work unless an explicit learned/profile mapping exists in that firmware build. No generic firmware MIDI Learn is assumed.
- **M55-CONTROL-DSP-01 — audible path:** for one parameter per exposed DSP page, capture a baseline and changed output under fixed note/velocity/patch conditions. A display-only value change is not a pass.
- **M55-CONTROL-STATE-01 — mode transition:** change page, toggle EDIT, enter/leave sequencer or arpeggiator mode, and verify encoder deltas are either applied to the visible target or explicitly rejected without silently disappearing.

Known source constraints to preserve in test expectations:

- K1–K4 are read into `edit_parameter()` only with EDIT enabled and outside sequencer/arpeggiator mode; otherwise deltas are drained.
- Firmware inbound parameter control is channel 16 / CC40–54. Outbound panel CC16–22 and MASTER CC7/39 are different directions/contracts.
- The firmware candidate does not provide the WebPlayer's arbitrary-CC MIDI Learn behavior.
- DSP module compilation and host DSP tests do not establish physical control exposure or audible operation.



### 2.1.1 M55 channel-16 inbound CC map — source-derived

At the exact PR #150 source HEAD above, `midi_apply_control_cc()` implements the following absolute 7-bit map. The input is normalized as `n = value / 127`; the map is firmware-specific and is not the physical encoder map.

| MIDI channel | CC | Target | Transform |
|---:|---:|---|---|
| 16 | 40 | VCF cutoff | `20 + 17980 × n²` Hz |
| 16 | 41 | VCF resonance | `0.96 × n` |
| 16 | 42 | VCA base gain | `2 × n` |
| 16 | 43 | LFO rate | `0.01 + 29.99 × n²` Hz |
| 16 | 44 | VCO 1 base frequency | `20 + 1980 × n²` Hz |
| 16 | 45 | VCO 2 base frequency | `20 + 1980 × n²` Hz |
| 16 | 46 | VCO 3 base frequency | `20 + 1980 × n²` Hz |
| 16 | 47 | Master gain | `1.5 × n` |
| 16 | 48 | VCO 1 pulse width | `0.05 + 0.90 × n` |
| 16 | 49 | VCO 2 pulse width | `0.05 + 0.90 × n` |
| 16 | 50 | VCO 3 pulse width | `0.05 + 0.90 × n` |
| 16 | 51 | Noise mix | `2 × n` |
| 16 | 52 | VCO 1 mix | `2 × n` |
| 16 | 53 | VCO 2 mix | `2 × n` |
| 16 | 54 | VCO 3 mix | `2 × n` |

The source ignores unsupported CCs. This inbound map does **not** expose every firmware-page parameter: the shown cases do not include EG attack/decay/sustain/release, dual-911 parameters, LFO waveform/pitch/amp depth, FX/reverb parameters or sequencer/960 settings. Those require separate physical-encoder/page tests or an explicitly added mapping; do not imply that CC40–54 covers the complete WebPlayer parameter surface.

The local encoder path is separate: K1–K4 call `edit_parameter()` only while EDIT is enabled and outside sequencer/arpeggiator mode. The test campaign must therefore verify the two paths independently and record EDIT state for every physical encoder run.

### 2.2 FM Tune / FM1UNE

Keep the FM Tune channel-1 protocol and project-owned learned CC profiles. Do not import Moog channel-16/CC40–54 or RemoteFM1 panel assignments.

Required checks:

- **FMT-CONTROL-01:** for each declared FM Tune mapping profile, inject its exact channel/controller/value sequence and verify one named parameter changes by the specified transform.
- **FMT-CONTROL-02:** verify WebPlayer Learn assignment, firmware/portable-runtime mapping and canonical C/WASM/firmware parameter semantics are consistent where the feature claims parity.
- **FMT-CONTROL-03:** test unknown CC, wrong channel, duplicate event, echo and profile switch; verify no unrelated parameter changes.
- **FMT-CONTROL-04:** verify the same selected parameter/value is visible in the active page and the update reaches the intended DSP path.
- **FMT-UI-01:** every WebPlayer-visible feature must have a named firmware access route or an explicit HOST REQUIRED / NOT IMPLEMENTED / HARDWARE NOT VERIFIED / DISABLED state, consistent with the existing PR #24 feature-access rule.

### 2.3 Roland S-760 × FM-1

Keep the Roland sampler/object model and its own control profile. Do not import Moog or FM Tune parameter assignments.

Required checks:

- **S760-CONTROL-01:** SELECT/PRESETS and each of the four parameter encoders must resolve to the currently focused Part/Patch/Partial/Sample object and a named editable field.
- **S760-CONTROL-02:** verify object selection, parameter mutation, dirty-state handling and explicit Save/Apply boundaries independently.
- **S760-CONTROL-03:** unsupported scaffold fields and functions must be visibly marked unavailable; encoder movement must not appear accepted when no backing behavior exists.
- **S760-CONTROL-04:** verify selected object/parameter/value feedback after every encoder action and after navigation/back.
- **S760-UI-01:** keep the complete 1200×675 virtual chassis and 240×240 TFT model distinct. Browser viewport fit does not prove physical TFT scaling or MCU rendering.

## 3. UI-002 — geometry and feature discoverability

### Host/WebPlayer layer

- Test the 1200×675 chassis at supported viewport sizes and orientations; no clipping of controls or critical labels.
- Test the 240×240 TFT region as a separate rendered element; do not infer its physical pixel behavior from the outer chassis.
- Every page exposes its current mode, selected object/parameter, four active control assignments and current values where four-knob editing is supported.
- Every feature in the WebPlayer feature registry is mapped to a reachable firmware route or an explicit unavailable status.
- Page navigation, back navigation and mode changes preserve a truthful selected-parameter context.

### Firmware screen layer

- Capture the actual 240×240 output from the named physical FM-1 and exact firmware package.
- Verify text bounds, clipping, scaling, contrast, refresh behavior and visibility of all four active parameter labels/values.
- Verify the displayed page corresponds to the physical control target.
- A page being visible is a discovery pass only; it is not a control, DSP or output pass.

## 4. Result recording template

Each project must record one row per feature/control path:

| Field | Required value |
|---|---|
| Project / requirement | Exact project and requirement ID |
| Test ID | CONTROL-001 or UI-002 plus project-local sub-ID |
| Source identity | Exact commit SHA |
| Firmware identity | Exact package SHA-256 and device firmware label; N/A only for host-only tests |
| Input | Physical control or external event, raw event bytes where applicable |
| Context | Page, mode, selected object and EDIT/lock state |
| Expected | Exact parameter/action, value transform and output effect |
| Observed | Actual state, display, runtime and output result |
| Evidence | Logs, MIDI trace, screen capture, audio measurement or test report |
| Result | PASS / FAIL / BLOCKED / INCONCLUSIVE / NOT-RUN |
| Limits | What this result does not establish |

Do not mark an end-to-end feature PASS if discovery, control, state, runtime, feedback or required output is missing. Use separate sub-results to identify the failing edge.

## 5. Governance

This matrix is a central acceptance contract only. Product implementation tests and mappings remain in their owning repositories. The owner-reported Moog result is not a new central CI pass and does not authorize a firmware change or flash. No PR is merged, no branch is changed, and no licence or deployment is altered by this document.
