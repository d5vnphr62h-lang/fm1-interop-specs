# Interspecs and Roland integration audit — 2027-01-02

**Audit date:** 2027-01-02  
**Repositories:** `d5vnphr62h-lang/fm1-interop-specs`, `d5vnphr62h-lang/rs760-for-fm1`  
**Purpose:** identify work that is incomplete, tested but not integrated, or represented by stale/inexact evidence.  
**Authority:** Interspecs is authoritative for shared interoperability specifications, reusable fixtures and cross-project evidence policy. Roland is authoritative for all S-760 implementation, tests, build evidence, sample formats and hardware status. This document does not supersede Roland-local source records.

## 1. Executive findings

1. **The Interspecs central validation work is substantial but remains on an unmerged Draft stack.** PR #19 is open/Draft and based on PR #18; its exact current head passed central CI, but the catalogue and synthetic fixtures do not run or certify downstream production adapters.
2. **The Android BLE-MIDI peer is built and host-tested, not physically interoperated.** PR #16's exact head passed the Android build workflow. Its handover explicitly leaves Nubia ↔ iPhone Bluefy testing, negotiated MTU/connection measurements, timeout/retry measurements and fault-injection controls open.
3. **Roland's latest CD-ROM, SMT and physical-layout changes are all tested on their current PR heads but remain unmerged.** PRs #41, #43, #44 and #45 each have successful exact-head host CI. They are separate stacked branches, not a completed integration into Roland `main`.
4. **The current Roland PR #45 is two commits behind its PR #43 base.** Its CI is green for its own head, but it does not include the two later base commits. This is a concrete integration gap, not a test failure.
5. **The G1/G2 page-pipeline work in Roland PR #37 is host-tested and has an isolated PI32v2 compile/link pass, but is not integrated into the production application or physically exercised.** G3 paged-PCM voice ownership remains a design contract.
6. **Old Interspecs evidence for Roland PR #37 is stale.** The current central evidence register still contains a historical record saying the current PR #37 tree lacks queue/cache/consumer/directory modules. That statement only applies to its recorded older source SHA; later current-branch evidence supersedes it.
7. **A number of older Roland branches contain passing tests but are still unmerged or only stacked onto Alpha/integration branches.** A green run on a branch is not evidence that the same code is in `main`.

## 2. Interspecs repository status

### 2.1 Current central PRs and exact evidence

| PR | Current state / head | Exact evidence | Audit disposition |
|---|---|---|---|
| #19 central validation hub | Open, Draft, unmerged; current audit branch is based on PR #18; latest workflow-triggering head `ff72c2f737f8127c0068304ccd70db329877d423` | [run #52962510539](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/52962510539), PASS on code/test head `cb20a93f2fad510405ce7e3ae9c1aa358a34c227`; [audit/evidence validation #53227687074](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/53227687074), PASS on `ff72c2f737f8127c0068304ccd70db329877d423`; later report-only documentation commits do not change the validated code/test files | Central catalogue, schema/semantic checks and preflight are tested. The branch remains a large unmerged Draft stack. The catalogue classifies work; it does not execute downstream suites. |
| #18 standard MIDI/USB/BLE boundary | Open, Draft, unmerged; `77bd48adaaafa49b9297bcdd23a53f3ace1da1a6` | [run #52032289961](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/52032289961), PASS on exact head | Logical MIDI, USB-MIDI and BLE-MIDI fixture decoders/encoders are validated in CI. GATT negotiation, live transport and physical hardware remain untested. |
| #13 Phase A measurement tools | Open, Draft, unmerged; `1b9caac8e11e0ae92bcc13aae79ee121ac358b63` | [run #51871861566](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51871861566), PASS on exact head | Sender/receiver measurement, export and mocked transport tests pass. It remains experimental tooling, not firmware or physical transport evidence. |
| #16 Android BLE-MIDI peer | Open, Draft, unmerged; `91808240fbe3be46319f19e40ae65e97d8aaff55`; based on #13 | [run #51944140214](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51944140214), PASS on exact head | Android app/test APK build passed. Physical Nubia ↔ iPhone Bluefy test, negotiated MTU and connection interval, timeout/retry/backoff measurements and manual fault injection remain open. |
| #15 downstream boundary sync | Open, Draft, unmerged; documentation-only | No workflow run found for the current head | Documentation reference only; not an integration or adoption result. |
| #20 reusable FM-1 firmware engineering research | Open, Draft, unmerged; documentation-only | No workflow run found for the current head | Research handover; no downstream implementation is included. |
| #21 Moog-first Remote Controller/AUv3 audit | Open, Draft, unmerged; based on #19 | No workflow run found for the current head | Documentation audit only; no physical FM-1 or GarageBand acceptance. |

PR #10 is closed without merge, but PR #13 is a descendant of its branch and its stated purpose is to consolidate the useful PR #10 work. It is therefore not safe to treat PR #10 as simply lost. PRs #12 and #14 are closed without merge; PR #16 is the newer Android peer branch based on PR #13. Before deleting or abandoning old branches, compare their unique changes against #16; no deletion is authorized by this audit.

### 2.2 Central tests that are not production integration

- `MAP-002` synthetic mapping replay passed, including identity/scale/offset/lookup and synthetic duplicate/echo suppression. It does not execute a Roland, Moog or FM1UNE production adapter.
- `ADAPTER-001` synthetic adapter lifecycle vectors passed. It does not prove OS port enumeration, physical FM-1 connection, reconnect behavior or production adapter conformance.
- USB/BLE-MIDI transport fixture and encoder checks passed centrally. They do not prove live GATT discovery, MTU negotiation, BLE clock correlation, real packet loss handling or FM-1 hardware behavior.
- The Roland MIDI source review maps the 27-key note path and host tests, but its mocked platform MIDI functions and PI32v2 compile probe are not physical USB/BLE or stock-FM-1 V16 mapping evidence.
- The central catalogue deliberately keeps project-local test suites in their owning repositories. Do not copy tests into Interspecs or infer that a catalogue row means the downstream project has adopted the contract.

### 2.3 Interspecs open decisions and cleanup

- Issue #17 remains open: stock FM-1 V16, RemoteFM1 custom firmware and project host adapters must remain distinct. Stock V16 control captures are not established; selecting a RemoteFM1 mode in a host UI is not a firmware handshake.
- The proposed v0.3 response/reassembly/retry timing values remain measurement-dependent. The previously discussed 2000 ms timeout is not confirmed as a normative or hardware-validated value.
- PR #19's evidence register contains historical Roland PR #37 records for older source SHA `a5cd4a67...`. Keep them as historical records, but do not describe them as current PR #37 evidence. Current Roland PR #37 evidence is separately recorded in Section 3.
- Interspecs PR #19, PR #18, PR #13 and PR #16 are all unmerged. No downstream product repository should be treated as automatically dependent on or synchronized with them.

## 3. Roland S-760 repository status

### 3.1 Current integration stack and branch topology

Roland `main` was observed at `b9905b7b4d9b1c4053ab4ab28bf157ac9a82ac15`. The current physical-function branch `work/s760-physical-function-keys-2026-12-31` is **255 commits ahead and 104 behind** `main`; it is a divergent feature/integration baseline, not a merged mainline state.

| PR | Head / base | Exact-head CI | State and integration note |
|---|---|---|---|
| #41 CD-ROM WAV-bank import | `df0d737a8a89115f70ba0f0a97d25143b152e04e` / physical-function branch | [run #53210704660](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/53210704660), PASS | Open/Draft/unmerged. 25 commits ahead of its physical-function base. Against `main`, the full branch stack is divergent (280 ahead, 104 behind). |
| #43 Partial SMT semantics | `24e99540e5d0ec8925785d76c8e0a0374a2f2d75` / physical-function branch | [run #53207221673](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/53207221673), PASS | Open/Draft/unmerged. Four commits ahead of its base; documentation/evidence only. |
| #44 literal FM-1 surface | `76c532a91e219acd9d85c0c1480dc1e3620389c6` / PR #41 branch | [run #53210481292](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/53210481292), PASS | Open/Draft/unmerged. It incorporates the latest PR #41 base through a two-parent merge commit; its automated UI tests do not establish physical button/encoder MIDI mapping. |
| #45 raw SMT decoder | `b0b9fdb12eacd21a09ccdb7a6c2413fac9a53a32` / PR #43 branch | [run #53208252689](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/53208252689), PASS | Open/Draft/unmerged. **Diverged from its PR #43 base: 22 commits ahead, 2 behind.** The passing run is for #45's own SHA, not the latest #43 base plus #45. Sync/revalidation is required before integration. |

The #41/#43/#44/#45 tests are current exact-head host evidence. They are not merge evidence, and none establishes the full physical FM-1 or iPhone CD-ROM-bank acceptance campaign.

### 3.2 Tested but not integrated — CD-ROM, PCM and WebPlayer

- The source ISO was structurally audited and the 562-WAV PCM bank was extracted and checksummed locally. The ZIP is not committed or attached as a GitHub Release asset; the repository contains the reproducible extractor, manifest and checksums.
- PR #41 contains the import UX, deterministic Sample-ID bank mapping and source evidence. Its latest exact-head full host CI passed. The full 562-WAV bank has not yet been accepted in iPhone Safari with a selected known Performance/Patch and audible original Sample playback.
- A single imported WAV was confirmed audible on iPhone. This is standalone audition only, not proof of CD-ROM Sample-to-PCM resolution or all 562 samples.
- The Sample-rate field is absent from the 48-byte parameter record; 44.1 kHz remains an explicit assumption, not source/hardware-confirmed.
- PR #25 has a successful exact-head CI record at `5aa063a3...`, but remains open/Draft on an Alpha feature branch. PR #27 was merged into the PR #25 branch, not into `main`. PR #26 is a separate integrated-branch port; its documented B14 test was added after the recorded run and the current head has no exact-head rerun in the retrieved evidence.
- PR #38's description records an older passing browser suite, but no Actions run was found for its current head `4d56a050...`. PR #39 has no workflow run found for its current head. Treat both as unverified at current HEAD, not as current green CI.
- PR #44's automated surface/layout pass is a browser/UI result only. Actual physical FM-1 function-key and encoder events, USB/BLE transport and application action mapping remain unverified.

### 3.3 Tested but not integrated — Partial SMT

- PR #43 records Roland-manual semantics and the source-image evidence; its exact-head CI passed.
- PR #45 adds raw Partial component parameter observations and decoder changes; its exact-head CI passed on its own head.
- PR #45 is two commits behind PR #43, so the two PRs are not yet a clean tested stack.
- The decoder is metadata-only. It does not implement full four-slot SMT playback, per-component gain/pan/tune, velocity ranges/fades, shared TVF/TVA behavior, loop playback or complete root-key behavior.
- The 22 same-stem L/R pairs and five non-adjacent component placements remain evidence observations, not a proven general stereo rule. Raw values such as pan 34/35/37 and TVF 255 must remain lossless until enum semantics are verified.
- Issue #42 remains open. Do not normalize non-adjacent slots or infer mixing behavior from the slot count.

### 3.4 Tested but not integrated — page pipeline and storage

- PR #37 exact head `c4fcec7b9bee35f087bec2e3772765fde6e00edd` passed three workflows: [G2 host #52962436859](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/52962436859), [G1 parser #52962436942](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/52962436942), and [isolated PI32v2 compile/link #52962436912](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/52962436912). PR #37 is still open/Draft/unmerged and six commits behind its `main` base.
- G2 queue/cache/consumer and G1 parser code are present in PR #37. The PI32v2 result is an isolated diagnostic compile/link; it does not prove production application integration, runtime ISR ordering/atomicity, WCET, storage latency, RAM fit of the complete product, or physical playback.
- G3 paged-PCM voice ownership remains design-only. The contiguous PCM engine has no paged-source resolver and no verified cache-page-handle retirement path for voice steal, natural end, release tail and phase overflow.
- PR #33 S7BC validator code was host-tested at code commit `1cc53baa...`; later documentation-only commits advanced the PR head to `56f9372...`. Its recorded PI32v2 application probe does **not** compile/link the new S7BC validator into the application. No safe internal flash allocation, writer, migration or rollback is approved.
- PR #30 SDK provenance checks passed on its exact head. This validates pinned SDK inputs only; it does not produce a complete `.fwsc` package.
- PR #37 still contains a mixed-scope cross-project reconciliation document. Its own review comment says generic reusable principles belong in Interspecs while S-760-specific numeric and protocol constraints remain in Roland. No split/move was observed in the current branch.

### 3.5 Older stacked PRs and workflow scope

- PR #21 is described as a documentation-only S7/Interspecs boundary note, but the Roland-local audit found a deploy workflow file in its diff. No deployment was performed. The PR description/scope must disclose that workflow addition or the workflow should be separated.
- PRs #35/#36 (workspace memory and shared FM-1 verification method), #32 (dispatch/timeout contract), #33 (S7BC), #37 (paged pipeline), #25/#26 (WAV import), and #30 (SDK provenance) remain open Draft branches. Their base relationships must be preserved during any future integration; a green run on a child or predecessor branch does not validate the current stack.
- PR #34 was merged into the Alpha feature branch, not `main`. PR #27 was merged into PR #25's feature branch, not `main`. These are branch-local integrations, not mainline completion.
- The old PR #20 integration branch is also open and unmerged. Do not assume it contains later #37/#41/#43/#44/#45 work.

## 4. Interspecs ↔ Roland contract boundary

The protocol boundary remains correct and must be preserved:

- Interspecs v0.3 uses the `F0 7D 03` discriminator and its own XOR-framed transport-independent envelope.
- Roland S7 SysEx v1 uses `F0 7D 53 37 01`, CRC16/CRC32 and its own slot-transfer state machine.
- The shared `0x7D` manufacturer placeholder does not make the protocols wire-compatible. Demultiplex before parser invocation; do not reuse fixtures as though they describe the same protocol.
- Generic principles that may be shared: generation-scoped validity, publish-after-validation, bounded handoff/backpressure, ownership lifetime, real-time separation and evidence-layer separation.
- Roland-only details stay in Roland: S7DR/S7PG semantics, queue/cache capacities, interrupt priorities, storage mapping, PCM/page behavior and exact FM-1 project mapping.
- Stock FM-1 V16, RemoteFM1 custom firmware and project host integrations remain separate identities.

## 5. Prioritized follow-up ledger

| Priority | Item | Required next evidence/action | Owning repo |
|---|---|---|---|
| P0 | PR #45 base drift | Include the two latest PR #43 commits and rerun full CI on the resulting exact head | Roland |
| P0 | Roland integration topology | Establish an owner-approved integration plan from the divergent physical-function branch to `main`; do not merge the whole stack implicitly | Roland |
| P1 | Stale central Roland evidence | Keep old PR #37 records historical and add/update only exact-SHA records for current Roland heads | Interspecs |
| P1 | PR #26/#38/#39 current-head evidence | Rerun or explicitly mark unverified; PR #26's B14 and PR #38/#39 current heads lack exact-head run evidence | Roland |
| P1 | S7BC integration | Decide whether S7BC remains a host/package validator only or gets a separately reviewed application integration plan; no flash allocation before complete firmware map and rollback contract | Roland |
| P1 | Full CD-ROM acceptance | Import all 562 WAVs on iPhone Safari; select a known Performance/Patch; record Sample coverage and audible playback | Roland |
| P1 | SMT runtime | Implement only evidence-supported slot behavior after #43/#45 are reconciled; add browser/C identity parity fixtures | Roland |
| P1 | G3 page/voice lifecycle | Convert the design proposal into a separate implementation and host/target test plan; prove page-handle retirement paths before PCM integration | Roland |
| P2 | Physical FM-1 controls and transport | Capture actual V16 button/encoder MIDI and test USB/BLE mapping independently from RemoteFM1 | Roland / hardware campaign |
| P2 | Android BLE peer | Run the documented Nubia ↔ iPhone Bluefy campaign and measure MTU/connection/timeout behavior | Interspecs |
| P2 | Shared-scope document cleanup | Move/rewrite only generic principles in Interspecs; retain S-760 implementation details in Roland | Both |

## 6. Change-control

This audit is a read-only assessment of GitHub state and recorded evidence. It does not authorize or perform merges, branch rewrites/deletions, firmware flashes, physical flash writes, deployment, license changes or physical hardware tests. All passing results remain bound to the exact source SHA and environment listed above.


## 7. Exact-head validation refresh — 2027-01-02

| PR | Current HEAD | Exact-head workflow | Result |
|---|---|---|---|
| #13 Phase A | `1b9caac8e11e0ae92bcc13aae79ee121ac358b63` | [Tests #51871861566](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51871861566); [Pages #51871857012](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51871857012) | Both SUCCESS. Test job passed syntax and protocol/metrics tests. Software/mock only. |
| #16 Android BLE-MIDI peer | `0822ee21f31067f50b037b92cab554ff32d6b033` | [PR #51943270494](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51943270494); [push #51943265435](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/51943265435) | Both SUCCESS on exact current head. Android debug APK assembled and uploaded. Physical Nubia ↔ iPhone Bluefy and transport measurements remain NOT RUN. |
| #18 standard MIDI/USB/BLE boundary | `77bd48adaaafa49b9297bcdd23a53f3ace1da1a6` | [PR #52032289961](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/52032289961) | SUCCESS on exact current head. Fixture/schema/vector validation only; no physical transport proof. |
| #19 central validation hub | `1f571bd222ca70d66598cf0efc5e4b90497f5523` | [PR #53229822321](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/53229822321) | SUCCESS on exact current head. Catalogue, preflight, mapping profiles, synthetic adapter lifecycle and evidence validation passed. Does not certify downstream or hardware. |

This refresh corrects the older PR #16 row above: its current documentation head now has fresh exact-head Android build evidence. It also confirms fresh exact-head validation for PR #18 and PR #19. All four PRs remain Open/Draft/unmerged.

### Physical transport boundary remains NOT RUN

- Real Nubia Z2462N / Android 16 BLE-MIDI peripheral ↔ iPhone Bluefy central pairing and bidirectional transfer.
- Negotiated ATT MTU, GATT characteristic payload size, connection interval and timing distribution on the real devices.
- Physical disconnect/reconnect, partial SysEx loss, timeout, retry/backoff, pause-between-frame and manual replay/conflict fault injection.
- Actual FM-1 USB-MIDI enumeration and host interoperability with firmware identity explicitly recorded (stock V16 vs RemoteFM1).
- GarageBand/iOS per-message compatibility and any requirement for a native CoreMIDI bridge.

No physical test was run as part of this follow-up. No firmware, downstream product source, licence, deployment or device state was changed.
