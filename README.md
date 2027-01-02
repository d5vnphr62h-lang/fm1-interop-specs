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

## Protocol baseline

The current proposal is **v0.3**, defined in [SPEC.md](SPEC.md). The earlier, incompatible v0.2 frame is retained in [docs/SPEC-v0.2.md](docs/SPEC-v0.2.md), with its historical fixtures in `test-vectors/v0.2-*.json`. The current v0.3 fixtures are in [test-vectors/v0.3-vectors.json](test-vectors/v0.3-vectors.json).

The v0.2 frame format (historical only) was:

```text
F0 7D msg_id seq total payload[0..N-1] xor_chk F7
```

- `F0` and `F7` delimit the SysEx message.
- `7D` is used as an experimental/non-commercial manufacturer ID in this proposal.
- `msg_id`, `seq`, `total`, payload bytes, and checksum are 7-bit values.
- Standard-profile payload limit: 16 bytes per frame.
- Checksum: 7-bit XOR of `msg_id`, `seq`, `total`, and payload bytes.
- This is XOR, not CRC.

v0.2 is superseded by v0.3 and is not compatible with it.

## Repository layout

- `SPEC.md` — normative/provisional protocol contract and unresolved decisions.
- `schemas/` — JSON Schema for the fixture catalogue.
- `docs/host-validation-run-sheet.md` — repeatable, evidence-labelled USB/BLE-MIDI host test procedure; all physical test rows start as NOT RUN.
- `test-vectors/` — SysEx v0.3 fixtures, proposed logical MIDI 1.0 event/transport fixtures, and exact-byte USB/BLE encoder golden vectors; these are not production-parser or hardware conformance evidence.
- `scripts/` — catalogue-level semantic checks for SysEx, logical MIDI 1.0, bounded USB/BLE-MIDI transport fixtures, and the 11-case transport encoder golden-vector catalogue; these are not production-parser conformance tests.
- `tests/` — unit tests for logical MIDI and transport fixture validators.
- `docs/` — architecture, transport, concurrency, test matrix, and integration boundaries.
- `.github/workflows/` — schema/catalogue validation only.

## Validation language

A schema or catalogue check can establish that the fixture files are structurally valid and internally consistent under the checks implemented here. It does **not** prove that a production parser, reassembler, transport, firmware, or physical FM-1 conforms.

Stateful fixtures must declare their initial reassembly state. Invalid or incomplete transfers must not mutate active application/DSP state; application-layer commit is a separate operation.

## License

[Apache License 2.0](LICENSE), chosen by the owner on 2026-12-24.

## Related projects — informational links only

All integrations below are **Proposal — Not Implemented / Not Hardware-Validated**. These links do not imply code sharing, dependency, implementation, or approval to modify those repositories.

- [FM Tune / FM1UNE](https://github.com/d5vnphr62h-lang/fm1une) — transport boundaries and compatibility notes only; no SysEx RX buffer or protocol implementation is implied.
- [Roland S-760 × FM-1](https://github.com/d5vnphr62h-lang/rs760-for-fm1) — potential future consumer for controlled sample, patch, and configuration transfer.
- [Moog Modeler 55](https://github.com/d5vnphr62h-lang/moog55) — potential future consumer for controlled parameter, patch, and matrix transfer.

Any future adoption must be proposed and validated separately in the relevant product repository, with its own CI, review, hardware acceptance, and explicit owner approval. No cross-repository writes or merges are authorized by this specification.

## Open decisions

1. Reassembly, response and retry limits per transport profile, after measurements.
2. Extend fixtures alongside parser and hardware validation.

See [SPEC.md](SPEC.md), [docs/test-matrix.md](docs/test-matrix.md), and [docs/project-status-and-integrations.md](docs/project-status-and-integrations.md).

## Firmware build, physical acceptance and flash gates (proposal)

- [Cross-project FM-1 firmware build, control-surface, display and installation gates](docs/fm1-firmware-acceptance-and-flash-gates.md)
- Four proposed catalogue entries: `FWBUILD-001`, `FWFLASH-001`, `HWCONTROL-001` and `HWDISPLAY-001`. These define validation work only; they are not results or flash authorization.

## Central validation hub (proposal)

- [Cross-project test inventory](docs/central-test-inventory.md)
- [Central validation architecture](docs/central-validation-architecture.md)
- [Proposed central test catalogue](docs/central-test-catalogue.md)
- [Machine-readable catalogue](test-vectors/central-test-catalogue.json) and [JSON Schema](schemas/central-test-catalogue.schema.json)
- No-device preflight classification: `python scripts/central_preflight.py`
- [Mapping profile and evidence register contract](docs/mapping-profile-and-evidence-register.md)
- [Mapping profile catalogue](test-vectors/mapping-profiles.json) and [mapping schema](schemas/mapping-profiles.schema.json)
- [Evidence register](test-vectors/evidence-register.json) and [evidence schema](schemas/evidence-register.schema.json)
- [Synthetic mapping replay vectors](test-vectors/mapping-replay-vectors.json) and [replay schema](schemas/mapping-replay-vectors.schema.json)
- [Synthetic adapter lifecycle contract](docs/synthetic-midi-adapter-lifecycle-contract.md)
- [Project adapter lifecycle traceability matrix](docs/central-adapter-lifecycle-traceability.md)
- [Synthetic adapter lifecycle contract vectors](test-vectors/adapter-lifecycle-vectors.json) and [schema](schemas/adapter-lifecycle-vectors.schema.json)
- [Moog FM1LINK source-reviewed adapter contract](docs/moog-fm1link-adapter-contract.md)
- [FM1UNE MIDI adapter source review](docs/fm1une-midi-adapter-source-review.md)
- [Roland FM-1 MIDI key-routing source review](docs/rs760-midi-key-routing-source-review.md)
- [Roland S-760 authoritative reconciliation and 2026-12-31 audit index](docs/roland-s760-authoritative-reconciliation-2026-12-31.md) — Roland-specific status is subordinate to the exact-source audit in `rs760-for-fm1`; the central evidence register indexes only bounded evidence claims; extended target-build records retain exact campaign metadata.
- [Interspecs/Roland integration audit — 2027-01-02](docs/audits/interspecs-roland-integration-audit-2027-01-02.md) — current PR topology, exact-head CI evidence, tested-but-unmerged work, stale records and remaining acceptance gates.

- [Moog WebPlayer/firmware parity post-mortem and cross-project lessons](docs/moog55-webplayer-firmware-parity-review-2026-12-27.md)

These documents index existing tests and define a shared test/evidence model. They do not move product tests, change downstream repositories, or claim unperformed hardware validation.


## WebPlayer-first shared-core architecture study

The cross-project architecture review is available in [docs/webplayer-first-shared-core-architecture-study-2026-12-27.md](docs/webplayer-first-shared-core-architecture-study-2026-12-27.md). It compares Moog Modeler 55, FM Tune and Roland S-760 × FM-1, proposes a shared FM-1 platform/control/validation foundation, and recommends WebPlayer-first development backed by portable project-specific cores. It does not merge the instrument engines or claim a common HAL already exists.


## Moog-first interoperability pilot

- [Moog FM-1 Remote Controller and Audio Unit interoperability audit](docs/moog-fm1-remote-controller-auv3-interoperability-audit-2026-12-31.md) — consolidates source-reviewed Moog RemoteFM1 work, the external RemoteFM1 AUv3 instrument/effect reference, project boundaries and evidence gates. This is documentation only; it does not imply product integration or hardware acceptance.
