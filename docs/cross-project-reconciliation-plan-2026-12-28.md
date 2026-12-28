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
| 2026-12-28 | Initial conclusions → Interspecs | This plan | To be filled after commit | OUTLINE ACTION |

