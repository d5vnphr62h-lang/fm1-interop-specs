# Project status and integration boundaries

**Overall status: Proposal — Not Implemented / Not Hardware-Validated**

This is a standalone interoperability proposal. It is not a shared library and does not create dependencies or authorize writes in product repositories.

## FM Tune / FM1UNE

https://github.com/d5vnphr62h-lang/fm1une

Potential scope: transport boundaries and compatibility notes only. No SysEx RX buffer, parser, or protocol implementation is asserted.

**Status: Proposal — Not Implemented / Not Hardware-Validated**

## Roland S-760 × FM-1

https://github.com/d5vnphr62h-lang/rs760-for-fm1

Potential scope: controlled sample, patch, and configuration transfer, subject to its storage, memory, and sampler architecture constraints.

**Status: Proposal — Not Implemented / Not Hardware-Validated**

## Moog Modeler 55

https://github.com/d5vnphr62h-lang/moog55

Potential scope: controlled parameter, patch, and matrix transfer, subject to its own engine and patch contracts.

**Status: Proposal — Not Implemented / Not Hardware-Validated**

## Reverse cross-reference audit — 2026-12-25

The central README and this document link to all three product repositories. The reverse-link check reviewed the downstream default-branch READMEs and relevant MIDI/protocol documentation, plus the selected open documentation/protocol PRs listed below. No direct link back to `fm1-interop-specs` was found in the reviewed downstream material. This is a bounded audit, not a claim that every historical branch and every file in every open PR was exhaustively searched.

| Downstream repository | Reviewed material / cross-project references | Reverse link to this repository | Protocol boundary / overlap |
|---|---|---|---|
| `fm1une` | Main README and `docs/MIDI_PROTOCOL.md`; Draft PR #43 (MIDI 1.0 normalization), #23 (Moog55 constraints), and #39 (Roland audit applicability). | Not found in reviewed material. | PR #43 normalizes complete MIDI 1.0 messages and keeps SysEx as an opaque payload; it explicitly does not interpret SysEx or implement USB/BLE packet codecs. This is adjacent to, but not a duplicate of, this repository's SysEx framing/reassembly proposal. PR #23 and #39 are documentation-only transfers of selected Moog/Roland engineering lessons. |
| `rs760-for-fm1` | Main branch README; Draft PR #4 S7 SysEx protocol; Draft PR #12 project-status/handover. | Not found in reviewed material. | S7 SysEx v1 is a Roland-specific 16 KiB sample-slot transfer protocol. Its envelope begins `F0 7D 53 37`, uses its own commands, 7-bit payload encoding and CRC16/CRC32 checks. This repository's v0.3 is a generic DATA/ACK/NACK framing proposal with a different header and XOR checksum. Both currently use placeholder manufacturer ID `0x7D`: they are not the same protocol, but a future shared MIDI endpoint needs an explicit protocol-demultiplexing/namespace rule. Do not silently substitute one for the other. |
| `moog55` | Main README and `docs/FM1_MIDI_TWOWAY_BLE.md`; Draft PRs #110–#112 (StateSync v1), #135 (Roland audit applicability), and #141 (project status). | Not found in reviewed material. | StateSync v1 uses project-specific CC55–59 transaction framing for a 15-parameter snapshot; PR #112 explicitly adds no SysEx. RemoteFM1 SysEx is a separate custom-firmware profile and is not this proposal. No current dependency on this repository is asserted. |

### Cross-project references already present elsewhere

- FM Tune Draft PR #23 documents selected Moog55 constraints for FM Tune.
- FM Tune Draft PR #39 documents which Roland S-760 audit principles do and do not transfer to FM Tune.
- Moog55 Draft PR #135 documents which Roland audit principles do and do not transfer to Moog55.
- Roland's Draft PR #12 project-status note explicitly requires keeping Roland separate from FM Tune and Moog55.
- These are project-to-project knowledge-transfer notes, not shared code or shared protocol dependencies. None of the reviewed notes links back to `fm1-interop-specs`.

### Required cross-reference discipline

1. Keep this repository as the sole source for the generic proposal's versioned framing rules and reusable generic fixtures.
2. Keep FM Tune MIDI 1.0 event normalization and project-specific CC/note semantics in FM Tune.
3. Keep S7 slot-image transfer, sample-slot safety, and S-760-specific commands in the Roland repository. Before any shared transport is proposed, define how S7 v1 and generic v0.3 are distinguished on the same MIDI/SysEx endpoint.
4. Keep M55 StateSync CC55–59 and RemoteFM1 custom-profile semantics in Moog55 unless a separate, reviewed adoption proposal is approved.
5. Any downstream adoption must link to the exact spec version and commit, state whether it reuses only framing or also message semantics, and maintain its own parser/adapter tests and hardware acceptance evidence.

## Repository cleanup checkpoint — 2026-12-25

- PR #11, the overlapping alternate Phase A measurement harness, was closed without merging. PR #10 remains the selected measurement-tools base; PR #12 remains the separate Android BLE-MIDI test peer built on #10.
- PR #10 (`claude/measure-tools`) remains open against `main`; exact-head CI run #51542604138 succeeded. GitHub currently reports `mergeable=false`. A compare against current `main` shows 2 commits ahead / 5 behind; investigate/reconcile this before considering integration.
- PR #12 (`chatgpt/android-ble-midi-peer`) remains Draft/open, has successful CI run #51661193062, and is based on PR #10's branch. It must remain stacked on #10 and must not be merged independently.
- PRs #2–#9 are merged and closed. Their eight corresponding topic branches were compared with `main`; each is 0 commits ahead and is therefore safe to delete as a stale branch. The connected GitHub actions available here do not expose branch deletion, so they remain present.
- PR #11 is closed and unmerged, but its branch (`tools/phase-a-measurement-harness`) is 11 commits ahead and 4 commits behind `main`. Do not delete it yet: preserve/export its unique work or explicitly discard it before branch removal.
- The repository itself should remain active: it owns the standalone specification, versioned schemas/fixtures, and the cross-project boundary register. No downstream product repository is a duplicate of it.
- Historical v0.2 schemas and fixtures remain useful as a versioned compatibility record; they are not redundant with v0.3 because the versions are explicitly incompatible.

## Adoption governance

Any product adoption must be a separate, explicit proposal in the target repository. It requires project-specific architecture review, independent code/security review, CI on the exact candidate commit, hardware acceptance where applicable, and explicit owner approval before merge, release, or firmware action.

No automatic cross-repository PR, push, merge, or dependency is authorized by a link in this repository. Do not modify product repositories as part of this proposal work.

## Downstream check — Moog M55 WebPlayer FM-1 controller profile (2027-01-02)

Moog55 WebPlayer PR [#213](https://github.com/d5vnphr62h-lang/moog55/pull/213) adds a product-specific decoder/profile for the M55 firmware's existing MIDI panel messages. The implementation is source-checked against the M55 firmware mapping (keys on channel 1; panel buttons and encoder CCs on channel 15) and keeps the distinct RemoteFM1 profile isolated. Its corrected exact-head WebPlayer CI run [53227491248](https://github.com/d5vnphr62h-lang/moog55/actions/runs/53227491248) passed, including FM1LINK integration and standalone browser validation.

**Interop boundary:** this is not an adoption of the generic framing/SysEx proposal in this repository. It uses ordinary MIDI 1.0 Note/CC semantics already defined by the M55 firmware; it does not implement, depend on, or modify the generic DATA/ACK/NACK framing proposal, SysEx transport, packet reassembly, or shared test vectors. Therefore no normative spec/schema/vector change is made here. Keep the M55 profile and its tests in the Moog55 repository; keep this repository's generic framing rules unchanged.

**Evidence limitation:** CI is software/browser evidence only. No physical FM-1 USB/BLE acceptance is claimed. PR #213 remains Draft/open and unmerged.

## Downstream check — Roland S-760 WebPlayer playback ownership (2027-01-02)

The Roland repository has a separate, isolated candidate branch:
[`integration/s760-interspecs-generation-ownership-2027-01-02`](https://github.com/d5vnphr62h-lang/rs760-for-fm1/tree/integration/s760-interspecs-generation-ownership-2027-01-02), exact head `8135964afd598f3ab4d5a30a16026f54ba4ed153`.

Project-local record:
[Interspecs applicability — Roland S-760 WebPlayer playback ownership](https://github.com/d5vnphr62h-lang/rs760-for-fm1/blob/integration/s760-interspecs-generation-ownership-2027-01-02/docs/architecture/INTERSPECS_ROLAND_PLAYBACK_OWNERSHIP_2027-01-02.md).

The candidate applies only the reusable principles of generation-scoped asynchronous validity, explicit per-request voice ownership and publish-after-validation:

- Pointer Note On requests are invalidated on pointer release, STOP, octave changes and sample-source replacement.
- A late `ensureAudio()`, file-read or decode completion cannot start a voice after its request becomes stale.
- A started voice is released by its exact voice object, preventing a same-note pointer release from releasing a different activation.
- The decoded cache is updated only after the request passes the epoch check.

Exact-head host workflow [run #53239477730](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/53239477730) passed: 44 WebPlayer tests, 7 CD-ROM graph Python tests, 5 portable PCM/key-state/sample-packer Python tests and the associated C host checks. This is host-only evidence; no iPhone, physical FM-1, USB-MIDI or BLE-MIDI acceptance is claimed. The candidate is not merged.

**Interop boundary unchanged:** generic SysEx v0.3 is not adopted. Roland S7 v1 uses a different signature, a 16 KiB slot-image transfer and CRC16/CRC32; generic v0.3 has a 2,032-byte assembled-message ceiling and XOR checksum. No shared runtime dependency or numeric protocol/cache policy is introduced. MIDI session/port/channel lifecycle remains a separate follow-up against the current WebPlayer branch.
