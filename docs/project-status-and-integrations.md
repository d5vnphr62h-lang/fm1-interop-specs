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

## Cross-project firmware engineering research — 2026-12-27

The reusable FM-1 platform, real-time audio, SRAM, concurrency, stereo-FX and M55 candidate findings are recorded in [fm1-firmware-engineering-research-2026-12-27.md](fm1-firmware-engineering-research-2026-12-27.md).

This is a shared engineering reference only:
- **Moog Modeler 55:** direct relevance to its current stereo renderer, voice-limit decision, PI32v2 timing gap, hot-path profiling and compact stereo-FX feasibility.
- **FM Tune / FM1UNE:** relevant platform practices for callback deadlines, block-size verification, DSP profiling, SPSC ownership and keeping control/transport work outside the audio callback. Pitch-tracking and audio-ingress acceptance remain FM Tune-specific.
- **Roland S-760 × FM-1:** relevant platform practices for bounded audio work, SRAM and memory budgeting, single-core baseline and target profiling. Sample streaming, sample conversion, sampler voices and S7 transfer remain Roland-specific.

These findings are review prompts, not approved product requirements. Do not copy another firmware's voice limit, effect algorithm, compiler assumptions, timing numbers or CPU2 design without project-specific analysis and target evidence.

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


## Downstream FM-1 transport observations — 2026-12-28

The cross-project firmware research note now indexes the FM-1 BLE-MIDI GATT/Note On-Off observation and the separate STRANGER SYNTH USB-audio capability lead recorded in Moog55 PRs #114 and #135. These are platform research leads only: they do not establish equivalent support in FM1UNE, Moog55 or Roland, and do not replace each project's own adapter, target-build or physical acceptance tests. The same note records that Roland's `__divdi3` finding must be reproduced independently before it is treated as a Moog55 or FM1UNE issue.


The same downstream audit also indexes Moog55 PR #158's distinction between source identity, logical event identity and transport-delivery identity. This is a reusable design consideration for FM1UNE and Roland as well as Moog, but is not yet a shared wire-protocol requirement. MIDI 1.0 payloads alone do not provide general origin correlation, so no pitch/time-based cross-transport deduplication is implied.


A further shared test consideration has been indexed from an owner-observed FM1UNE Android/Arturia MiniLab session: CC120 and CC123 were assigned to separate pads, and the WebPlayer stopped sounding when both were used while a note was held. The observation is not a raw capture and does not isolate either controller. The cross-project note therefore calls for separate CC120/CC123 tests, source/channel isolation and audible release-vs-immediate-silence checks; it does not prescribe an implementation.


## Downstream Moog55 event-ownership and queue audit — 2026-12-28

Moog55's source reconciliation found a 128-slot/127-usable SPSC event ring with a 16-entry critical Note Off reserve, a 96-token app source-owner table, and a two-sided global panic barrier (main-loop ownership/output reset plus audio-side queue discard and voice release). The PI32v2 implementation explicitly assumes one main-loop producer and one audio consumer; CPU2 or extra producers require a different synchronization design.

The reusable Interspecs findings are identity separation, source-scoped ownership, critical-release admission, explicit overflow recovery and RESYNC convergence. **The Moog numeric queue capacity/reserve and its panic implementation are not shared requirements.** FM1UNE and Roland must independently review their own queue/owner models and retain their own platform constraints.

Moog's new per-patch 952-inspired mono retrigger feature is project-specific and remains in Draft PR #165; no FM Tune pitch-recovery logic is shared or imported. See [Moog reconciliation PR #164](https://github.com/d5vnphr62h-lang/moog55/pull/164) and [implementation PR #165](https://github.com/d5vnphr62h-lang/moog55/pull/165).
