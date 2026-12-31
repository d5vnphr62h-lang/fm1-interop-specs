# Cross-project reconciliation plan — Interspecs → Moog 55 / Roland S-760 / FM Tune

Date: 2026-12-28
Status: **DRAFT / OUTLINE ACTION / OWNER REVIEW REQUIRED**. This is a coordination plan and initial set of conclusions, not an implementation specification or authorization to mutate product code.

## 1. Purpose

Use `fm1-interop-specs` as the coordination and evidence-contract repository for genuinely reusable FM-1 interoperability rules, then maintain explicit, project-local companion notes in each product repository:

- `d5vnphr62h-lang/moog55`
- `d5vnphr62h-lang/rs760-for-fm1`
- `d5vnphr62h-lang/fm1une` (FM Tune)

The work is iterative and bidirectional. Interspecs is not treated as a one-way source of requirements: each project must be inspected at its own exact branch/commit, its actual architecture and existing tests must be compared with the shared proposal, and findings must be fed back into Interspecs. Project-specific conclusions then return to the relevant product repository as a clearly labelled draft/addendum. Every loop records source SHA, file/blob identity, evidence class, destination and readback verification.

## 2. Initial conclusions before downstream edits

These are the initial conclusions from the currently inspected repository material and the FM1UNE recovery audit. They are hypotheses to validate against the exact project snapshots, not blanket requirements.

### 2.1 Shared principles that may belong in Interspecs

1. **Evidence identity:** every claim must name repository, branch/commit SHA, source/test file and evidence class. CI evidence is only valid for the exact SHA and named workflow.
2. **Ownership and lifecycle:** each mutable runtime state domain has a defined owner, lifetime, writer and reset/invalidation rule.
3. **Transport discontinuity:** dropped, missing, reordered or replaced input must not silently concatenate unrelated stream segments. The mechanism and severity are transport-specific.
4. **Realtime boundary:** callbacks/interrupt paths must have bounded work, no blocking locks or dynamic allocation, and explicit buffer ownership.
5. **Recovery is not a generic memset:** preserve configuration and unrelated runtime state; invalidate only the state whose continuity has been broken.
6. **Cross-project verification:** use shared vectors/contracts only where semantics genuinely match; keep product-specific test fixtures and implementation details in the owning repository.
7. **No hardware inference:** host tests, browser tests, target compile/link, and physical hardware evidence remain separate.

### 2.2 Project boundaries — initial position

**Moog Modeler 55**
- README describes a synth engine with WebPlayer, 27-key FM-1 surface, MIDI/BLE/USB integration and a portable C engine direction.
- The FM Tune voice-input pitch detector, vocal input pipeline and its Option B / PR #54 detector profiles must not be transplanted into Moog.
- Potentially reusable topics are FM-1 MIDI transport/event ownership, two-way parameter feedback, note ownership, panic/All Notes Off semantics, callback/queue boundaries, state synchronization, target evidence and hardware rollback.
- Any audio discontinuity/recovery contract must be derived from Moog's own voice, sequencer and MIDI architecture; it is not automatically the same as a microphone pitch-tracking session.

**Roland S-760 × FM-1**
- README defines a sampler instrument with Volume → Performance → Patch → Partial → Sample hierarchy, not a generic WAV player.
- FM Tune pitch tracking and Moog synth voice semantics do not apply to the S-760 sample engine.
- Potentially reusable topics are FM-1 MIDI transport/control semantics, bounded buffer ownership, cache/page request lifecycle, generation/cancellation of stale sample-page requests, DMA/consumer boundaries, and evidence/rollback conventions.
- Any page-stream discontinuity or recovery contract must be derived from the Roland page-request/cache/PCM pipeline, not copied from the FM Tune audio-window coordinator.

**FM Tune / FM1UNE**
- The current project-specific YIN and recovery audit is the authoritative place for pitch detector, input session, analysis window, guard/slew/shifter/dynamics/EQ and WebWorklet recovery details.
- Interspecs may hold only reusable cross-project principles and test/evidence conventions. Detector profiles, YIN thresholds, RMS fixtures and FM Tune-specific state machines stay in FM1UNE documentation.
- Option B remains the owner-approved baseline; PR #54 decimated YIN remains a separate candidate and is not promoted by this plan.

## 3. Required bidirectional audit loop

For each project, repeat this sequence rather than doing a one-time copy:

1. **Interspecs baseline:** inspect relevant shared contract, existing project links and prior evidence.
2. **Project audit:** inspect README, architecture, handover, relevant source, tests, current branch and exact candidate SHA. Distinguish current default branch from feature/audit branches.
3. **Own conclusions:** write a project-specific assessment first, including what applies, what does not apply, conflicts, missing evidence and risks.
4. **Interspecs update:** record only reusable cross-project findings, with a link to the project-local evidence. Do not copy project-specific implementation details into a universal contract.
5. **Project-local update:** add a companion draft in that product repo with its exact source snapshot, project-specific implications, test proposals and links back to Interspecs.
6. **Readback:** fetch both updated documents and verify the actual contents, commit SHA and blob SHA.
7. **Reconcile:** compare the two records. If one side reveals a correction, update the other side in a new sequential commit and repeat readback.
8. **Report:** list exactly which repositories and files changed, branch/commit/blob identities, and what was deliberately not changed.

## 4. Initial work order

### Phase A — Interspecs outline (this document)
- Establish the repository boundaries, own initial conclusions, bidirectional loop and per-project destinations.
- Do not yet make any product-repository edits.

### Phase B — Moog 55
- Reinspect the latest Moog cross-project audit, firmware portability investigation, MIDI state-sync design, BLE/USB transport notes and relevant runtime/test files.
- Determine which Interspecs contracts are applicable to Moog and which must be explicitly excluded.
- Write a Moog-local companion note; then reconcile reusable findings back into Interspecs.

### Phase C — Roland S-760
- Reinspect the latest page-request pipeline contract, firmware conversion roadmap, shared workspace memory-lifetime note, PCM/cache/consumer implementation and tests.
- Determine where generation, cancellation, buffer lifetime and stale-request prevention resemble shared principles but differ from audio-session recovery.
- Write a Roland-local companion note; then reconcile reusable findings back into Interspecs.

### Phase D — FM Tune / FM1UNE
- Reinspect the latest YIN detector and PI32v2 audit, recovery coordinator proposal, API matrix, firmware scaffold and test inventory.
- Reconcile project-specific details against the shared principles without moving detector policy into Interspecs.
- Write/update FM1UNE-local companion note and then update Interspecs with reusable conclusions.

### Phase E — cross-project consistency pass
- Compare all three project notes against the Interspecs outline.
- Remove accidental cross-project assumptions and duplicate normative definitions.
- Confirm links, exact SHAs, evidence classes, unresolved decisions and no unauthorized code/PR/firmware changes.

## 5. Proposed document destinations

| Repository | Proposed project-local destination | Purpose |
|---|---|---|
| `fm1-interop-specs` | `docs/cross-project-reconciliation-plan-2026-12-28.md` | Shared outline, boundaries, evidence links and reconciliation log |
| `moog55` | `docs/architecture/interspecs-moog55-cross-project-reconciliation-2026-12-28.md` | Moog-specific applicability, exclusions, source evidence and test proposals |
| `rs760-for-fm1` | `docs/architecture/interspecs-roland-s760-cross-project-reconciliation-2026-12-28.md` | S-760-specific applicability, exclusions, source evidence and test proposals |
| `fm1une` | `docs/architecture/interspecs-fm1une-recovery-and-detector-reconciliation-2026-12-28.md` | FM Tune-specific mapping to the latest detector/recovery audit |

The product destination paths are proposals; inspect each repository before creating a file, and use an existing suitable document if that avoids duplication. Do not overwrite an existing file without fetching and reconciling its current contents.

## 6. Governance and non-goals

- Documentation-only until the owner explicitly authorizes implementation.
- No merges, PR creation/retargeting, code changes, test changes, release/deployment, firmware flash, hardware mutation or license changes.
- Do not assume the same FM-1 hardware revision, SDK, BLE stack, audio path, memory map or callback topology across projects.
- Do not treat a shared contract as proof of product conformance.
- Do not infer that a finding belongs in all three projects merely because each uses FM-1.
- Keep source provenance, test identity and evidence scope explicit.
- Project-specific implementation proposals remain drafts and require project-owner approval.

## 7. Reconciliation log

| Date | Direction | Repository/file | Commit/blob | Status |
|---|---|---|---|---|
| 2026-12-28 | Initial conclusions → Interspecs | This plan | Initial commit `b1066c99acdf06b1a1b1dabf17fc2918c994ae86`; latest reconciliation commit recorded below | OUTLINE ACTION COMPLETE |
| 2026-12-28 | Moog audit → project note → Interspecs | `moog55` + this plan | Project note `4296e70f17849ded2be3f7bf17a070d88d196c78`; Interspecs commit `acbd499a53bae732019c011a7592f45dd80dae6f` (subsequently consolidated) | READBACK VERIFIED |
| 2026-12-28 | Roland audit → project note → Interspecs | `rs760-for-fm1` + this plan | Project note `a28756f7e9f9852da4381b793924f3b0f5850879`; Interspecs commit `ad5be9affab9a6b6a17f2c54b6a130fadde02dde` (subsequently consolidated) | READBACK VERIFIED |
| 2026-12-28 | FM Tune audit → project note → Interspecs | `fm1une` + this plan | Project note `96d28e869d6346b83841461b13955fc11f2488bc`; Interspecs commit `9c098d4c0a12ef36670882cdab2416a7d48659d0` (subsequently consolidated) | READBACK VERIFIED |
| 2026-12-28 | Cross-project consistency pass | All four repositories | Interspecs final consolidation commit `a6c48637d7fc24b87740ea574747b2a3422ad6c3` | READBACK VERIFIED |



## 8. Phase B result — Moog 55 project audit and reconciliation

**Project-local conclusions recorded first:** [Moog Modeler 55 Interspecs reconciliation](https://github.com/d5vnphr62h-lang/moog55/blob/076bbc8d34412811eb3423b434db94b9465d08e9/docs/architecture/interspecs-moog55-cross-project-reconciliation-2026-12-28.md).

### Audited material

- Moog cross-project audit: `docs/audits/REPOSITORY_CLEANUP_CROSS_PROJECT_AUDIT_2026-12-28.md`, blob `108e97805bae068223b7c0ec8444c499c67f6931`, on `docs/moog55-cross-project-audit-2026-12-28`.
- Moog candidate referenced by that audit: PR #163 HEAD `2cac52e8f04b13afb2f4336f97abd450e0bdc771`; PR #150 Draft/HOLD.
- Event routing proposal: `docs/FM1_EVENT_ROUTING.md`, blob `ed2b4e8e66c10d73309736e8d7e509b64caf93c0`.
- USB/BLE profile boundary: `docs/FM1_MIDI_TWOWAY_BLE.md`, blob `490d980a1df678c5ecee2d13bce44bc4628b9c43`.
- Firmware roadmap: `docs/FIRMWARE_ROADMAP.md`, blob `ed542fe8232ece582ee05000c6d8343620560439`.

### Reusable findings accepted into the shared index

1. **Event identity:** source identity, logical event identity and transport-delivery identity are distinct. MIDI 1.0 does not provide general origin correlation; application-level metadata is required.
2. **Critical event overflow:** bounded event queues need explicit critical-release handling; ordinary traffic must not silently consume all capacity needed for Note Off/STOP/PANIC.
3. **Realtime/feedback separation:** musical DSP events and non-realtime display/host feedback require separate paths and different coalescing rules.
4. **State convergence:** RESYNC needs an authority, snapshot-versus-delta distinction and generation/version so stale state cannot overwrite newer local edits.
5. **Evidence discipline:** host validation, target package build, target runtime and physical FM-1 validation remain separate evidence levels.

### Explicit exclusions

M55's channel allocation, CC40–54 map, 128-entry event ring, 16-entry Note Off reserve, patch queue implementation, sequencer behavior and synth-module routing remain project-local. FM Tune YIN, PCM window, pitch-control and vocal-effect recovery policies are not Moog requirements. Roland sample-page generation/cancellation is not MIDI note ownership.

### Reconciliation status

- Moog-local companion note created and readback-verified: commit `4296e70f17849ded2be3f7bf17a070d88d196c78`, blob `49826dc6116c60d4ba8abb110d159a3a0c69acfe`.
- No Moog source/tests/PR metadata/firmware/hardware changed.
- Follow-up needed: inspect exact native event-ring, patch-queue, owner-token and panic-flag source/test blobs; reconcile latest PR #163/#165 CI and FM1Kit package/recovery status before upgrading evidence claims.



## 9. Phase C result — Roland S-760 project audit and reconciliation

**Project-local conclusions recorded first:** [Roland S-760 × FM-1 Interspecs reconciliation](https://github.com/d5vnphr62h-lang/rs760-for-fm1/blob/09be629f8f45ceafdf2b2fd56d95dd0f0cf0ee81/docs/architecture/interspecs-roland-s760-cross-project-reconciliation-2026-12-28.md).

### Audited material

- `docs/S760_PAGE_REQUEST_PIPELINE_INTEGRATION_CONTRACT.md`, blob `d36b5621f9273bc01412927e11be55143c63e24b`, branch `docs/s760-page-request-pipeline-contract-2026-12-28`.
- Exact source commit for PI32v2 run #304: `a5cd4a67a901b884a444a4987e9e725ccf9b7b80`.
- Target link workflow run #304 / ID `52333889532`; host validation runs #1/#2 and extended run #11 are recorded against the same source commit.
- Firmware conversion roadmap: `docs/RS760_WEBPLAYER_TO_FIRMWARE_ROADMAP_2026-12-27.md`, blob `6a3d296da09cd61210021828f7fe58555f9d8bd3`.
- Transfer audit proposal: `docs/RS760_WEBPLAYER_TO_FIRMWARE_TRANSFER_AUDIT_PROPOSAL_2026-12-28.md`, blob `7024ad986b0e0c660170df569a4886844edf535b`.
- Voice ownership: `docs/s760-pcm-p1-voice-ownership.md`, blob `86f380937667f5546f750b63d1c62b46d77c6a67`.
- Resource plan: `docs/fm1-sample-engine-resource-plan.md`, blob `9e4027faf0e61112435c1e47bed39ec042f08b61`.

### Reusable findings accepted into the shared index

1. **Generation-scoped asynchronous validity:** stale work items must be rejected when their owning session/directory generation is no longer active.
2. **Publish-after-validation:** buffers/data are not made visible to realtime consumers until initialization, exact-length validation and integrity checks complete.
3. **Bounded queue/backpressure:** capacity, overflow, consumer budget and retry behavior must be explicit; item-count bounds alone do not prove elapsed-time bounds.
4. **Ownership/lifetime:** sample buffers remain pinned while active/releasing voices or queued commands can reference them.
5. **Realtime separation:** storage, CRC, directory parsing and blocking operations remain outside the audio ISR.
6. **Evidence layers:** target symbol closure is distinct from live application instances/callsites, target runtime timing and physical storage/playback.

### Explicit exclusions

S7DR format/CRC, page/cache capacities, max-eight consumer drain, cache eviction and retry policy, sample voice handles, SMT semantics, Dinghy `st_read()` return convention, flash map and rollback gates remain Roland-specific. The FM Tune PCM analysis-window and pitch-control recovery API is not applicable. Moog MIDI owner tokens do not replace sample-page request identity.

### Reconciliation status

- Roland-local companion note created and readback-verified: commit `a28756f7e9f9852da4381b793924f3b0f5850879`, blob `764fb7207253ec59fd3ec10614a80e4402d4556b`.
- No Roland source/tests/PR metadata/firmware/storage/hardware changed.
- Follow-up: re-audit the newest target-link/application-ELF work beyond run #304; the contract's run #304 proves symbol closure only, not live pipeline integration. Confirm retry/backpressure, readiness and page pinning before target integration.



## 10. Phase D result — FM Tune / FM1UNE project audit and reconciliation

**Project-local conclusions recorded first:** [FM Tune / FM1UNE Interspecs reconciliation](https://github.com/d5vnphr62h-lang/fm1une/blob/88eefed12b7c958c5043b5f490d2b2b306400a21/docs/architecture/interspecs-fm1une-recovery-and-detector-reconciliation-2026-12-28.md).

### Audited material

- FM1UNE PR #54 candidate HEAD: `314686c12b51a46fef72e20b38cf05e47268963f`.
- Active Worklet: `web-player/worklet/fm1-media-processor.js`, blob `bea250ff3fcafedff7de97210c93851e7e79e5da`.
- C detector: `dsp-core/src/fm1_pitch_detect.c`, blob `849749ff12c75ae6fedffe21d5028c4f10d3f8e1`.
- Portable runtime: `firmware/portable/fm1_firmware_runtime.c`, blob `a2e4c6b4d5bffa1e899be44f0280f1a28a52a53d`.
- Audio input: `firmware/portable/fm1_audio_input.c`, blob `262d1539d277624c9abbf3becbcb7dfe3d1cf705`.
- Project audit commit `a6f596658824c1f4499673a713a2fd66739af7e4`, blob `d1448385abce6959ce7bf760f5f3e6599c4a3099`.

### Reusable findings accepted into the shared index

1. **Generation-scoped validity:** data and state from an invalidated session must not influence later accepted work.
2. **Single-writer ownership:** every mutable buffer/state domain has an explicit owner and lifetime.
3. **Bounded realtime handoff:** callbacks cannot block/allocate; overflow must be explicit and must invalidate or reject work safely.
4. **Publish-after-validation/readiness:** a consumer must not observe partially initialized or unvalidated data.
5. **Evidence ladder:** host tests, target compile/link, live application integration, target timing and physical hardware are distinct.

### Explicit exclusions

Option B, PR #54 decimated YIN, YIN/FIR/CMND/RMS, 2048/4096 frame rules, PCM ring/hop, pitch guard/slew/shifter/dynamics/EQ reset semantics, REC-12 and Worklet effects remain FM Tune-specific. These are not universal FM-1 APIs.

### Reconciliation status

- FM1UNE-local companion note created and readback-verified: commit `96d28e869d6346b83841461b13955fc11f2488bc`, blob `3c98de18959c6e2ffac417f9a5b85a5095c09d01`.
- No FM1UNE code/tests/PR metadata/firmware/hardware changed.
- Option B remains baseline; PR #54 remains a separate candidate.
- Follow-up: verify current PR #54 and firmware scaffold status before implementation; retain open owner decisions for gap classes, output policy, effects, dynamics/EQ and sequence behavior.



## 11. Phase E result — cross-project consistency pass

### 11.1 Final cross-project conclusions

The three repositories share a small set of engineering principles, but they do **not** share one runtime recovery implementation:

| Project | Identity/generation protects | Queue or async path | Failure/recovery concept | Project-local owner |
|---|---|---|---|---|
| Moog Modeler 55 | MIDI source owner, pitch/note ownership, route and panic epoch/barrier | DSP event SPSC, patch/FX queues, external MIDI routes | Preserve critical Note Off; global panic barrier if reserve exhausted; reconcile host state with versioned RESYNC proposal | M55 app/event router and audio engine |
| Roland S-760 | Sample-directory/page generation and voice/sample references | Audio command SPSC plus separate page-request queue and mainloop consumer | Reject stale requests; publish only validated pages; cache/read retry/backpressure and readiness gates | S-760 app, page/cache service and PCM voice owner |
| FM Tune / FM1UNE | Audio session generation, PCM window, estimate and correction state | Audio input ingress → window assembler → detector → correction chain | Invalidate old PCM/target/state; fresh full frame; policy-selected resets and output re-entry | FM1UNE audio-session/recovery coordinator |

**Shared contract:** work and mutable state must be tied to the correct owner/session generation; stale work cannot be accepted after the owning context changes; queue capacity, overflow, publication, buffer lifetime and realtime boundaries must be explicit; evidence must identify the exact source and execution layer.

**Not shared:** a generic queue capacity, universal SPSC synchronization primitive, common reset mask, common panic behavior, common audio generation meaning, detector algorithm or storage/page retry policy.

### 11.2 Important differences found by source cross-check

- M55 target queue is documented in its header as single-core PI32v2 SPSC; the source explicitly warns that adding CPU2 or another producer requires replacing the synchronization path. The app uses a two-sided panic barrier around ownership reset and audio queue flush.
- Roland has at least two queue roles with different capacities and semantics: a 64-entry audio command queue and a separate page-request ring with 15 usable entries. The command queue is also explicitly single-core SPSC; the page-request consumer is mainloop-only. Current app source still has silent audio output, so page-request target-link evidence must not be called live playback integration.
- FM1UNE's issue is different again: missing-input handling leaves Worklet analysis and correction state alive, and the portable audio input and pitch runtime are not connected by an end-to-end coordinator in the inspected candidate.

These differences invalidate any attempt to copy a single reset/queue implementation across the three products.

### 11.3 Project-local notes and final readback identities

| Project | Repository / branch | Latest companion-note commit | Blob | Readback |
|---|---|---|---|---|
| Moog 55 | `moog55` / `docs/moog55-cross-project-audit-2026-12-28` | `4296e70f17849ded2be3f7bf17a070d88d196c78` | `49826dc6116c60d4ba8abb110d159a3a0c69acfe` | Verified; includes source-level queue/panic follow-up |
| Roland S-760 | `rs760-for-fm1` / `docs/s760-page-request-pipeline-contract-2026-12-28` | `a28756f7e9f9852da4381b793924f3b0f5850879` | `764fb7207253ec59fd3ec10614a80e4402d4556b` | Verified; includes audio-command queue and silent-app boundary |
| FM Tune | `fm1une` / `docs/yin-detector-audit-2026-12-28` | `96d28e869d6346b83841461b13955fc11f2488bc` | `3c98de18959c6e2ffac417f9a5b85a5095c09d01` | Verified; retains Option B and PR #54 distinction |

All three project notes link back to the live Interspecs reconciliation branch. Each note starts with its own project-specific conclusions and links to the relevant source audit. The project-specific details remain in their owning repositories.

### 11.4 Remaining audit work

This is a documentation reconciliation, not completion of the full firmware audit. The next deeper pass should:
1. inspect the latest exact Moog PR #150/#163/#165/#156/#158 candidate relationships and source/test evidence, including the pending FM1Kit package/recovery workflow;
2. inspect the newest Roland target-link/application-ELF work after the #304 source snapshot and prove live instances/callsites, readiness and actual queue producer/consumer integration;
3. inspect the latest FM1UNE PR #54 and firmware scaffold status before any recovery API implementation;
4. update each project and this Interspecs index again when new exact-SHA evidence is available.

### 11.5 Governance and changes

Only documentation files were added/updated in the following branches:
- Interspecs: this reconciliation plan;
- Moog: project-specific companion note;
- Roland: project-specific companion note;
- FM Tune: project-specific companion note.

No product source, tests, PR metadata, firmware package, physical storage, hardware, deployment or licenses were changed. No branch was merged and no firmware was flashed.


## 12. Current project-status comparison

The follow-up exact-PR and exact-workflow comparison is recorded in [cross-project-status-comparison-2026-12-28.md](https://github.com/d5vnphr62h-lang/fm1-interop-specs/blob/617fbfe822c12c8a86ac376a563fd30244825e2f/docs/cross-project-status-comparison-2026-12-28.md).

Latest project-note status updates:
- Moog 55: commit b909aaa95cb38884a79535b5fdaac132c391fb36; current exact PR #150/#163/#165 branch graph, host/persistence/target job results, cancelled FM1Kit audit and 31 main-side commits are recorded.
- Roland S-760: commit a14fb222cb941ee5de98b760661d51cfc033a448; PR #20 vs PR #37 divergence, exact-head host pass, source-blob mismatch with historical target-link run #304 and silent app_audio() boundary are recorded.
- FM Tune: commit c60dfc939af142ba6a767bb505f3b9d580dde4d7; PR #24/#54/#59/#60/#61 status, isolated target bring-up, detector evidence and the firmware-source-of-truth wording conflict are recorded.

Current comparative conclusions:
1. Moog's app/MIDI adapter integration is now implemented in Draft PR #165 on exact head `388bb1459ca39ce25eb2c099101752692856f95c`; host, persistence and PI32v2 target build pass. Remaining gates include the queued FM1Kit static package/recovery audit, candidate reconciliation with current main and later hardware validation.
2. Roland's current firmware base is the main-based PR #37 line; PR #20's tested browser changes must be reconciled selectively, not imported as a whole old branch. Re-run target link on exact PR #37 head.
3. FM Tune must resolve the firmware-source-of-truth wording before feature inventory freeze; then integrate detector and MIDI/output host branches into the firmware-first line selectively.
4. Interspecs PR #19's central test hub is useful for catalogue/preflight validation but its machine-readable evidence register is not yet synchronized with all latest project runs. Correct the Moog queued-vs-cancelled audit status and add current exact-SHA downstream evidence before calling it a live status register.

All updates remain documentation-only. No product implementation, PR metadata, merge, deployment, firmware flash, hardware mutation or license change was performed.
Latest correction: Roland PR #37 is now at head 2384775f6ec37b4d5777f2da1e0e2f432ff34567. Its latest host workflow passed on prior head a14fb222..., but the workflow checks out pinned source a5cd4a67... for the production parser/queue sources; it does not test the current PR #37 production source files. The 512-page benchmark is host-only, not target WCET. Interspecs PR #19 is now at documentation-only head b7eed81d..., while its latest schema/vector CI pass is on prior code/test head e1642583.... See the linked comparison for exact evidence boundaries.


## 13. Moog55 owner-routing reconciliation update — 2026-12-28

The previous comparison listed M55 app/MIDI adapter integration as a remaining implementation task. That is now superseded by Moog Draft PR #165, exact head `388bb1459ca39ce25eb2c099101752692856f95c`.

- Patch-local 952 configuration is in `m55_patch_t`; factory patches remain OFF, INIT/user patches can opt in, and schema 1/2/3 migrate with OFF defaults to schema 4.
- The app's `note_owners[128][12]` remains the authoritative source-owner table. The helper is a per-pitch refcount/priority selector fed by accepted app owner transitions.
- App routing now handles first gate, retrigger, pitch-only priority handoff, final critical release, deferred patch changes and panic reset.
- Host validation #52361435895, persistence/storage #52361435894 and PI32v2 target build #52361435959 pass on the exact head.
- Package SHA-256: `b38f16b402378c721928c70fed70477e2ecc3842865111bea518a0cec6908ce9`.
- FM1Kit static package/recovery audit remains queued; no physical hardware or WCET validation is claimed.

Cross-project consequence: retain the reusable review principles in this Interspecs repository (source identity vs logical event identity vs transport delivery; source-scoped ownership; critical-release admission; overflow/panic/RESYNC convergence; explicit SPSC producer topology). Do not export M55's numeric queue capacity/reserve or its 952 feature as shared requirements. FM1UNE and Roland remain responsible for their own runtime-specific ownership, queue and recovery contracts.


## 14. Roland S-760 exact-head reconciliation update — 2026-12-30

The Roland-local companion note was reconciled to the current PR #37 candidate and narrowed to project-specific conclusions:
[Roland S-760 × FM-1 Interspecs project-local reconciliation](https://github.com/d5vnphr62h-lang/rs760-for-fm1/blob/273402ebda4b01b0621462e905a2c1a22b043d26/docs/architecture/interspecs-roland-s760-cross-project-reconciliation-2026-12-28.md).

### Exact project identity and current evidence

- Repository: `d5vnphr62h-lang/rs760-for-fm1`.
- PR #37 remains Draft/open/unmerged, base `main`, exact head `f0e5f8c613ffe161486fe0c4832377d719447ce7`.
- Exact-head push workflows: page pipeline host #168, G2 PI32v2 compile/size probe #19, and G1 parser #113 all PASS.
- Exact-head pull-request workflows: page pipeline host #169 and G1 parser #114 both PASS.
- The current PR branch contains the queue, consumer, cache, directory and readiness-gate modules. Older project notes describing those modules as absent referred to earlier PR heads and are superseded.
- Historical target-link run #304 remains evidence only for source commit `a5cd4a67a901b884a444a4987e9e725ccf9b7b80`; it is not a current PR #37 exact-head application-link result.

### Target code-generation evidence boundary

The Roland project independently verified the SHA-256 of the G2 PI32v2 run #18 artifact:
`7eb349097f92a92f1bdd5d2396297d77d7e0bfcc55398db33c0e7391d3e0f03d`.

The inspected disassembly showed byte-width queue index and readiness accesses, word-aligned queue overflow and cache pin counters, queue entry writes before head publication, and CLI / CSYNC+STI in cache mutator critical sections. The exact-head run #19 compile/size probe passed on `f0e5f8c...`. Reported ABI type sizes total 26,105 bytes (queue 200, cache 8,488, directory 16,392, consumer workspace 1,024, readiness gate 1). These are type sizes, not a linker allocation map.

This is compiler/code-layout evidence only. It does not prove target bus atomicity, interrupt priority or masking behaviour, nested-interrupt behaviour, memory-system ordering, target timing, full application RAM allocation, or live ISR/application integration. The readiness gate remains isolated; the app audio callback remains silent and no G2 producer is connected.

### Shared-vs-project-specific reconciliation

The reusable principles were already indexed in sections 9 and 11: generation-scoped validity, publish-after-validation/readiness, bounded queue/backpressure, ownership lifetime, realtime separation and the evidence ladder. No new universal runtime API or numeric queue/cache requirement is inferred.

The Roland-local note retains the implementation-specific details: S7DR/S7PG semantics, 16-entry/15-usable request ring, max-eight consumer drain, eight cache slots, drop/retry/eviction behaviour, Dinghy storage-read convention, PI32v2 IRQ assumptions, parser performance and sample-page/voice lifetime.

### Remaining project-local gates

1. Confirm ALNK0 interrupt priority and whether the target CLI section masks it.
2. Confirm target byte/word access indivisibility and publication assumptions.
3. Establish full linker RAM allocation and actual application-owned instances.
4. Produce a current-head target application-link probe with real call sites, not forced symbol inclusion alone.
5. Measure PI32v2 parser and main-loop service worst-case time.
6. Define cache-full recovery, storage retry/backoff, time/byte service budgets and underrun behaviour.
7. Prove cache-page lifetime across active/releasing voices before enabling playback.
8. Keep physical storage mapping, V16 readback, hardware playback and firmware flash blocked pending owner-approved evidence.

The Roland companion note and this central index were updated sequentially and are to be read back by exact branch/commit. No product runtime source, tests, PR metadata, firmware, physical storage, hardware or licenses were changed; no merge or flash was performed.


## 15. Roland target startup / IRQ source audit — 2026-12-30

The Roland project-local companion note now includes a pinned Dinghy startup and IRQ-source audit:
[Roland S-760 × FM-1 Interspecs project-local reconciliation](https://github.com/d5vnphr62h-lang/rs760-for-fm1/blob/0c8c2be4b8f19533d2f6746ba383f58166e0c65d/docs/architecture/interspecs-roland-s760-cross-project-reconciliation-2026-12-28.md).

Pinned upstream identity: `zvenson/dinghy@14cda7a85d867d9fce7fdc1359b811866cad360e`.
- `firmware/src/platform.c`, blob `dbd8b685ab01dc92ef6571293851ec9c42795677`: ALNK0 is configured with priority argument 3, TIMER5 with priority argument 4; startup enables all IRQs before calling `app_main()`.
- `firmware/hal/fm1_irq.h`, blob `f76f3f6a94ca34804dd809cab8cf07fff96ee12e`: priority encoding and CLI / CSYNC+STI helper definitions.
- `firmware/hal/fm1_isr.S`, blob `7bf35833e90f8f2429e614eedfc2348b914f5def`: assembly ISR wrapper and CSYNC before RTI.

This confirms source-level setup and startup order, not silicon-level priority arbitration, global-mask coverage, access atomicity or measured deadline safety.

The exact PR #37 G2 run #19 artifact (ID `18261063716`) was independently SHA-256 verified as `5dc8f9adf1a310482a36564d8ad2bdf9c570409e1fa854f18a22479728149e24`. It contains separate object compilations/disassemblies and ABI type-size output, not a complete application ELF or linker map. The readiness gate's barriers compile to no target instruction; byte/word accesses and the configured CLI critical sections still require target memory/interrupt validation. The 32-bit queue overflow diagnostic and cache pin counter also remain dependent on target word-access atomicity; the overflow getter must not be used for correctness/control.

The revised target-runtime gates are: prove CLI/ICFG behaviour on the target, validate aligned byte/word access indivisibility, test readiness with the real ISR enabled before `app_main()`, measure IRQ-masked section duration against the audio deadline, and produce a full application ELF/map with live instances/callsites.

No shared numeric requirement or generic runtime API is introduced. These IRQ priorities, queue/cache counters, readiness gate and audio integration details remain Roland/Dinghy-specific. No G2 ISR integration, product source change, merge, firmware flash, physical storage mutation or license change was performed.


## 16. PI32v2 atomic-toolchain documentation lead — not promoted to evidence

The Roland audit also checked the public `tidelands/pi32v2-isa` `docs/TOOLCHAIN.md`. It documents `__atomic_*` / `__sync_*` support up to 32 bits and interrupt masking/shared-core-lock handling for read-modify-write operations. However, the documentation's current example release is `pi32v2-23.1.8-6`, while the Roland G2 workflow pins `pi32v2-23.1.7-2`.

This is therefore only a follow-up research lead, not evidence for the pinned compiler build or for atomicity of ordinary volatile accesses. G2 currently uses volatile fields plus compiler barriers, not atomic builtins. Any future builtin-based design must be tested with the exact pinned compiler, disassembly/runtime-helper inspection and worst-case interrupt-mask timing. Do not infer bus atomicity or memory-ordering guarantees from the generic compiler documentation.

The Roland-local audit records this version boundary. No cross-project atomic API or implementation requirement is proposed.

## 17. Roland documentation scope reconciliation and exact-head host results — 2026-12-30

The Roland-local companion note was revised to keep this Interspecs repository as the home for reusable principles and the Roland repository as the home for S-760 implementation details:
[Roland S-760 × FM-1 Interspecs project-local reconciliation](https://github.com/d5vnphr62h-lang/rs760-for-fm1/blob/0c8c2be4b8f19533d2f6746ba383f58166e0c65d/docs/architecture/interspecs-roland-s760-cross-project-reconciliation-2026-12-28.md).

The local note now maps the shared principles to Roland's sample-directory/page generation, S7PG validation/publication, 15-usable-entry request ring, max-eight consumer drain, cache-page pin lifetime, ALNK0 realtime boundary and the separate host/target/hardware evidence gates. It does not define a shared queue API, generic synchronization primitive, universal reset policy or cross-project numeric requirement.

PR #37 remains Draft/open/unmerged. The product-code baseline `f25c43a47ca2cd68dcbd7e212b3f0057fa5de1d9` has these successful exact-source host runs:

| Workflow | Run | Result |
|---|---:|---|
| Page pipeline host tests, PR | 184 / 52809787322 | PASS — strict C99 plus ASan/UBSan queue, cache, readiness, consumer and directory tests |
| G1 S7DR parser tests, PR | 129 / 52809787263 | PASS — strict C99 plus ASan/UBSan |
| Page pipeline host tests, push | 183 / 52809776754 | PASS |
| G1 S7DR parser tests, push | 128 / 52809776758 | PASS |

The later Roland-local documentation commits do not change the tested product code. G2 PI32v2 compile/size run #19 remains tied to earlier source head `f0e5f8c613ffe161486fe0c4832377d719447ce7`; it is not a full application link or target-runtime proof. There is still no current PR product-code-head application ELF/map, target atomicity test, live readiness/ALNK0 test or measured IRQ-mask deadline result.

Reusable generation, publication, backpressure, ownership, realtime-boundary and evidence principles remain indexed in this central plan. S7DR/S7PG details, Roland queue/cache sizes, drop/retry/eviction behaviour, Dinghy startup and storage adapter semantics, parser performance and page/voice ownership remain project-local.

No product source, tests, PR metadata, firmware, physical storage, hardware or licenses were changed. No merge or firmware flash was performed.


## 18. Roland S-760 authoritative cross-repository reconciliation — 2026-12-31

**Authority update:** the Roland repository is authoritative for Roland-specific implementation, tests, build evidence and hardware status. This Interspecs plan is a secondary index of reusable principles and exact evidence references. If an Interspecs snapshot is older or conflicts with Roland, mark it historical/superseded and follow the Roland exact-commit record.

Roland PR #37 is Draft/open/unmerged at `a815695d92539a6e2e0fa222f50807f31c18e743`. Its latest functional G2 diagnostic source is `fdec0e8845f3a7a0e5286c8ac9e0e8771c71662b`; the PR head is three documentation-only commits ahead. The current G2 host result [#52868202363](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/52868202363) and isolated PI32v2 diagnostic compile/link [#52868202395](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/52868202395) are now indexed in the Interspecs evidence register at [the exact central commit](https://github.com/d5vnphr62h-lang/fm1-interop-specs/commit/62f1937d31c7eeb6c828fd8a545aa5bbf5077e6e).

The older central records tied to Roland source `a5cd4a67...` remain historical and valid only for that source. Their limitation saying the page queue/cache/consumer/directory modules are absent from current PR #37 is superseded for the current branch: those modules exist in the current Roland PR tree. Do not delete the historical records; add exact-current records and preserve their original limitations.

The authoritative Roland audit is [ROLAND_INTERSPECS_CROSS_REPO_AUDIT_2026-12-31.md](https://github.com/d5vnphr62h-lang/rs760-for-fm1/blob/3c4fd89f486aed141ee18f5933672c0ddd0cd610/docs/validation/ROLAND_INTERSPECS_CROSS_REPO_AUDIT_2026-12-31.md). The Interspecs-side index is [roland-s760-authoritative-reconciliation-2026-12-31.md](https://github.com/d5vnphr62h-lang/fm1-interop-specs/blob/9433f4adc2a74d7baefe9b71d7c31c2096c17ffe/docs/roland-s760-authoritative-reconciliation-2026-12-31.md).

Important boundaries remain unchanged:
- S7DR v1 is the streaming directory/page-table format; its entries describe raw mono PCM16 pages up to 512 frames / 1,024 bytes.
- S7PG v1 is a separate self-describing sample-payload/import format.
- G2 host and isolated target compile/link results do not prove live ISR integration, target atomicity, target runtime timing or physical playback.
- G3 paged PCM voice ownership remains a design contract, not an implemented resolver/lifecycle.
- Physical storage mapping, safe flash allocation, V16 readback and firmware flash remain blocked pending separate owner-approved evidence.

Shared principles remain generation-scoped validity, publish-after-validation, bounded handoff/backpressure, explicit ownership lifetime, real-time separation and evidence-layer separation. Roland-specific capacities, IRQ priorities, storage conventions, format semantics and voice/page lifecycle must not be promoted into universal numeric or runtime requirements.

No product source, firmware, physical storage, license or deployment was changed. No merge or flash was performed.


### Exact-head refresh after the Roland audit documentation update

The Roland PR #37 branch advanced to `7bd6ed4406fba26ee3c2402c0fdfac1b1bd212a3` after two new documentation-only commits added the 2026-12-31 cross-repository audit and linked it from the Roland reconciliation note. Comparing that head with functional G2 source `fdec0e8845f3a7a0e5286c8ac9e0e8771c71662b` shows five commits ahead and changes only in the two G2 validation documents plus the new audit and cross-reference documents. No product source changed. The Roland PR remains Draft/open/unmerged.


The reconciled Interspecs PR #19 data/catalogue head `30e0e2115f3027e8ba6b23abe01d479cf7c5acde` passed central validation in [run #52871768844](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/52871768844), including all schema/semantic steps and 114/114 Python tests. The later Interspecs audit-document commit is documentation-only.

## 2026-12-31 follow-up — Roland G2 display diagnostic

The older Roland status snapshots above are historical. The latest authoritative Roland PR #37 head is `f4f31e77db5d78c14a8f83858b629a22c594f72a`, Draft/open/unmerged. The isolated display-equipped G2 source compiled at exact commit `c0d94bb20d29944d2e2750fb472ae63216048940`.

- G2 isolated PI32v2 compile/link with FM-1 LCD diagnostics: [run #52961845342](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/52961845342) — PASS.
- G2 host exact-head tests: [run #52961845351](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/52961845351) — PASS.
- G1 parser exact-head tests: [run #52961845356](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/52961845356) — PASS.
- Artifact [18329345232](https://api.github.com/repos/d5vnphr62h-lang/rs760-for-fm1/actions/artifacts/18329345232); ZIP SHA-256 `713a077aa7f1da861ad65c64f180fcf8f0c3a19f4fd90436283220b3df864a1e`; ELF SHA-256 `e4492e5a365b505f6a9b68c65888fbfbcea94e16021b3517321b7cceeedee59b`.
- All 13 embedded manifest entries were independently verified and the undefined-symbol report was empty.

The central evidence register now includes `s760.g2-lcd-isolated-target.52961845342` at its new exact data head. This remains isolated target-toolchain compile/link evidence only. No display runtime, target interrupt behavior, production G2 integration, timing or physical playback is proven. IRQ-1 is not invoked by `app_main()` and remains NOT RUN. No flash or merge was performed.

The current Roland audit is [ROLAND_INTERSPECS_CROSS_REPO_AUDIT_2026-12-31.md](https://github.com/d5vnphr62h-lang/rs760-for-fm1/blob/f4f31e77db5d78c14a8f83858b629a22c594f72a/docs/validation/ROLAND_INTERSPECS_CROSS_REPO_AUDIT_2026-12-31.md). Roland remains authoritative for Roland-specific status; this PR #20 document is only a secondary cross-project snapshot.


The central Interspecs evidence-register validation has now completed successfully: [run #52962411470](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/52962411470) passed all workflow steps, including evidence schema/semantic validation and **114/114 Python tests**, on data head `62c60a312f09bb7abd4639e3b8cadc509d3f5d48`. The later PR #19 reconciliation-document-only commit does not alter the validated evidence register. The new exact-current Roland build record `s760.g2-lcd-isolated-target.52962275914` is therefore validated centrally as a scoped compile/link record, not as hardware-runtime evidence.


The current Roland PR #37 documentation head is now `c4fcec7b9bee35f087bec2e3772765fde6e00edd`. Since the exact-head diagnostic build at `f4f31e77db5d78c14a8f83858b629a22c594f72a`, only the Roland diagnostic report and cross-repository audit documents changed. No diagnostic source or workflow input changed. The build remains valid for the unchanged diagnostic source and workflow; no runtime claim is implied.
