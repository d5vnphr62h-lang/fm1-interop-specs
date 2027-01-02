# Cross-project concurrency and evidence reference

**Status:** Informational, product-neutral reference. This document defines no product implementation, runtime dependency, catalogue entry, or hardware-conformance claim.

Reusable cross-project review topics include:

- **SPSC ownership:** identify the producer and consumer contexts explicitly; do not apply an SPSC contract to multiple producers without a separately reviewed MPSC design.
- **Bounded queues and overflow:** define physical and usable capacity, index semantics, overflow/loss behavior, recovery, and reset semantics.
- **Event ordering and source identity:** specify ordering guarantees and the identity scope needed to distinguish independent event sources.
- **Disconnect cleanup, panic and RESYNC:** define ownership release, stale-event handling, recovery barriers, and observable post-recovery state.
- **Evidence-layer separation:** distinguish static/source review, host tests, cross-compilation, target execution, and physical hardware acceptance. Evidence at one layer does not imply a pass at another.

These are review prompts, not a normative cross-project implementation contract. Product-specific data structures, capacities, memory layout, atomic assumptions, MIDI mappings, DSP behavior, patch semantics, and firmware logic remain in their owning repositories.

## M55 project-specific work package

The M55-native validator/SPSC investigation is owned by `d5vnphr62h-lang/moog55`. Its complete project-specific workplan and evidence context were relocated with provenance preserved:

- [M55 native validator/SPSC work package](https://github.com/d5vnphr62h-lang/moog55/blob/docs/m55-validator-spsc-workplan-relocation-2027-01-02/docs/design/M55_NATIVE_VALIDATOR_SPSC_WORKPLAN_2027-01-02.md)
- Control Room disposition: [CR-DEC-INTERSPECS-001](https://github.com/d5vnphr62h-lang/fm1-interop-specs/pull/19#issuecomment-8301761600)

This pointer is informational only. It creates no dependency, shared catalogue row, or claim that M55-specific behavior is standardized by InterSpecs.
