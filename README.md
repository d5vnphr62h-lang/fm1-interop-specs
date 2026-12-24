# FM-1 Interoperability Specifications

**Status: Proposal — Not Implemented / Not Hardware-Validated**

This repository is a standalone proposal for transport-independent interoperability contracts, protocol framing, bounded buffering, and reusable test vectors for FM-1-related tools. It is a specification and validation-fixture repository, not firmware and not a shared runtime dependency.

## Goals

- Define a transport boundary for USB-MIDI 1.0 and BLE-MIDI.
- Normalize transport-specific framing before parsing common MIDI SysEx byte streams.
- Specify bounded, allocation-free receive/reassembly behavior suitable for embedded systems.
- Maintain machine-readable protocol fixtures and structural/semantic catalogue checks.
- Provide a controlled basis for future, separately reviewed integrations.

## Non-goals

- No firmware implementation or shared C headers.
- No automatic dependency from any product repository.
- No firmware flashing, deployment, or device configuration.
- No claim of parser conformance or hardware validation.
- No license is selected by this repository yet; adding a LICENSE file requires explicit owner approval.

## Protocol baseline

The initial reviewed proposal is protocol v0.2:

```text
F0 7D msg_id seq total payload[0..N-1] xor_chk F7
```

- `F0` and `F7` delimit the SysEx message.
- `7D` is used as an experimental/non-commercial manufacturer ID in this proposal.
- `msg_id`, `seq`, `total`, payload bytes, and checksum are 7-bit values.
- Standard-profile payload limit: 16 bytes per frame.
- Checksum: 7-bit XOR of `msg_id`, `seq`, `total`, and payload bytes.
- This is XOR, not CRC.

The v0.2 format is provisional. Version/type fields, transaction-ID lifecycle, ACK/NACK opcodes, retry policy, and transport-specific limits remain open for v0.3.

## Repository layout

- `SPEC.md` — normative/provisional protocol contract and unresolved decisions.
- `schemas/` — JSON Schema for the fixture catalogue.
- `test-vectors/` — reviewed test-vector fixtures; not production-parser test results.
- `scripts/` — catalogue-level semantic checks, not parser conformance tests.
- `docs/` — architecture, transport, concurrency, test matrix, and integration boundaries.
- `.github/workflows/` — schema/catalogue validation only.

## Validation language

A schema or catalogue check can establish that the fixture files are structurally valid and internally consistent under the checks implemented here. It does **not** prove that a production parser, reassembler, transport, firmware, or physical FM-1 conforms.

Stateful fixtures must declare their initial reassembly state. Invalid or incomplete transfers must not mutate active application/DSP state; application-layer commit is a separate operation.

## Related projects — informational links only

All integrations below are **Proposal — Not Implemented / Not Hardware-Validated**. These links do not imply code sharing, dependency, implementation, or approval to modify those repositories.

- [FM Tune / FM1UNE](https://github.com/d5vnphr62h-lang/fm1une) — transport boundaries and compatibility notes only; no SysEx RX buffer or protocol implementation is implied.
- [Roland S-760 × FM-1](https://github.com/d5vnphr62h-lang/rs760-for-fm1) — potential future consumer for controlled sample, patch, and configuration transfer.
- [Moog Modeler 55](https://github.com/d5vnphr62h-lang/moog55) — potential future consumer for controlled parameter, patch, and matrix transfer.

Any future adoption must be proposed and validated separately in the relevant product repository, with its own CI, review, hardware acceptance, and explicit owner approval. No cross-repository writes or merges are authorized by this specification.

## Open decisions

1. Add explicit protocol version and message type fields, preserving or superseding v0.2 framing.
2. Define exact ACK/NACK opcodes and message-level versus frame-level acknowledgement.
3. Define transaction-ID reuse, wrap, expiry, and conflict handling.
4. Set payload, timeout, and retry limits for each supported transport profile.
5. Select a license only after explicit approval.
6. Extend fixtures only alongside documented parser and hardware validation.

See [SPEC.md](SPEC.md), [docs/test-matrix.md](docs/test-matrix.md), and [docs/project-status-and-integrations.md](docs/project-status-and-integrations.md).
