# M55 MIDI-controller and DAW applicability note

**Date:** 2027-01-02  
**Status:** Cross-project applicability record; no normative spec change and no production implementation.

## M55-side audit

The full M55 architecture, branch, CI and acceptance audit is maintained in the Moog repository:

- [M55 MIDI controller and DAW integration audit](https://github.com/d5vnphr62h-lang/moog55/blob/docs/m55-midi-daw-integration-audit-2027-01-02/docs/audits/M55_MIDI_CONTROLLER_DAW_INTEGRATION_AUDIT_2027-01-02.md)
- M55 report commit: `9de13bd50c26baabcde9e0df31d6616d96fcb47e`

M55 WebPlayer PR #213 defines a product-specific M55 firmware profile for standard MIDI 1.0 messages. PR #215 integrates that profile with the visual controls candidate. M55 firmware PR #223 adds BLE peripheral pairing UI. These remain separate Draft PRs and are not an end-to-end DAW chain.

## InterSpecs applicability

InterSpecs v0.2 and v0.3 describe generic SysEx framing/reassembly proposals. Both are explicitly not implemented and not hardware-validated; v0.3 is incompatible with v0.2.

For ordinary M55 MIDI controller/instrument traffic (Note On/Off, CC, pitch bend, clock and transport), the directly relevant reusable concepts are:
- transport-specific decoding before a normalized MIDI byte/event interface;
- explicit source and connection identity;
- bounded buffering and clear concurrency ownership;
- source-scoped Note Off / disconnect cleanup;
- deterministic overflow recovery and resynchronization;
- test-layer separation between fixtures, parser/runtime, transport and physical hardware.

M55 does **not** need the InterSpecs SysEx DATA/ACK/NACK framing proposal to implement ordinary MIDI controller or AUv3 instrument behavior. No M55 implementation of v0.2/v0.3 framing, checksum, ACK/NACK, reassembly or completion-cache semantics is asserted.

## FM1UNE boundary

FM1UNE PR #77 (`d6187db9481a4584629780b17a5e237f03459dbb`) is a separate consolidated candidate containing a CoreMIDI/WKWebView bridge, source-aware WebPlayer routing and portable C MIDI parser/router/runtime. It is a useful implementation reference, not a shared library or an M55 dependency. Do not copy FM Tune-specific CC maps, pitch-correction behavior or runtime code into M55.

## Required adoption discipline

Any future M55 adoption must:
1. identify the exact InterSpecs version and commit;
2. state whether it adopts only generic lifecycle/transport principles or a specific SysEx framing version;
3. keep M55-specific channel maps, parameter semantics and RemoteFM1 behavior in the Moog repository;
4. add M55-owned tests and exact-head CI;
5. require physical FM-1 acceptance where transport behavior is claimed.

This note does not change `SPEC.md`, schemas or test vectors. It creates no dependency, shared code, PR merge, deployment or hardware claim.
