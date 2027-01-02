# Cross-project audit applicability and evidence governance

Date: 2026-12-27
Status: Audit governance note. Documentation only; no product implementation is authorized.

## Purpose

Use Interspecs as a source of generic interoperability and reliability principles, while keeping protocol contracts and project implementations independent. A finding in one repository becomes a finding in another project only after an explicit applicability review against that project's own architecture and source.

## Three evidence and applicability layers

1. **Generic engineering principles — potentially transferable.** Examples: bounded receive and reassembly buffers; explicit memory and concurrency ownership; no unsafe heap allocation in ISR/audio callbacks; validation before processing or commit; ACK only after successful application commit; explicit error classification and consistent counters; canonical cross-platform test vectors.
2. **Interspecs protocol requirements — conditional.** Manufacturer ID 0x7D, frame format, DATA/ACK/NACK codes, rejected-message slot, eight-entry cache, 30-second retention, 16-byte payload limit and stop-and-wait rules apply only to implementations that explicitly adopt the relevant Interspecs version/profile. They are not general FM-1 requirements.
3. **Project-specific implementation findings — local until proven otherwise.** A JavaScript validation-order defect or manufacturer-ID counter bug in Interspecs is an Interspecs implementation finding. It must not be attributed to M55, FM Tune or Roland without independent source inspection.

## Project applicability register

| Project | Audit focus | Adoption boundary |
|---|---|---|
| Moog Modeler 55 | Own transport, bounded buffers, reassembly, ACK/NACK semantics, concurrency and ownership | Preserve M55 protocol and DSP contracts; do not transplant Interspecs framing or counters unless explicitly adopted |
| FM Tune / FM1UNE | Firmware-first transport architecture, MIDI routing, bounded buffers, error handling and hardware communication | Validate against FM Tune's own transport and runtime; do not assume Interspecs wire compatibility |
| Roland S-760 × FM-1 | Host communication, sample/preset transfer, transport reliability, reassembly and application commit | Preserve Roland object model and project transport decisions; Interspecs details are optional, not default |

## Interspecs audit correction round — local scope

The following proposed work belongs to the Interspecs repository only:
- Add/complete V3-23 and V3-24.
- Correct JavaScript rejected-slot validation order and manufacturer-ID classification.
- Make Android vector assertions check relevant counter deltas on every step, including explicit zero deltas.
- Add CI verification that the Android resource vector file is byte-identical to the canonical vector file.
- Harden `frame()` and `split()` input validation.
- Update Android handover documentation with current evidence.

V3-20 reassembly timeout remains an unresolved specification decision. Do not silently choose a timeout or change the timeout contract as part of this correction round. Physical Nubia-to-iPhone BLE interoperability remains hardware-pending.

## Evidence and CI boundaries

- PR #13 measurement tools: workflow run 51871861566.
- PR #16 Android peer: workflow run 51944140214.
- The Android workflow runs JVM tests, builds the debug APK and uploads its artifact; it does not execute the JavaScript measurement tests. Keep those claims and evidence attributed to the appropriate workflow.
- Preserve exact candidate HEAD association when reporting either run. A green run is evidence only for the commit and jobs it actually tested.
- The reported Android vector coverage is partial: 21 of 22 scenarios are exercised by the current JavaScript and Android test implementations; V3-20 is deliberately excluded pending timeout definition. The vector file's current “Proposed — not executed” wording is therefore inaccurate and should be corrected as documentation, without implying complete end-to-end conformance.

## Cross-project review procedure

For every candidate transferable principle or issue:
1. State the generic principle without importing protocol-specific constants.
2. Identify the target project's own architecture, protocol and execution context.
3. Inspect the exact target branch/HEAD and locate the corresponding code path.
4. Classify the result as applicable, not applicable, already satisfied, unresolved, or hardware-pending.
5. Record evidence type and source revision; separate source-inspected facts from derived conclusions and hypotheses.
6. Propose a project-local change only after reporting the audit. No automatic implementation, merge, firmware flash or licence change is authorized.

## Governance

Keep the three product repositories separate. Do not create a shared HAL or force a common wire protocol merely because an engineering principle is shared. Different project-specific HALs and transport adapters are acceptable. This document is an audit framework, not an implementation mandate.
