# Roland S-760 × FM-1 — authoritative downstream reconciliation

**Date:** 2026-12-31  
**Authority:** The Roland repository `d5vnphr62h-lang/rs760-for-fm1` is authoritative for Roland-specific source, implementation, tests, build evidence, architecture and hardware status. This Interspecs document is a secondary index only. If its snapshot is older or conflicts with Roland, the Roland record wins and this document must be corrected.

## Authoritative Roland audit

See the [Roland-local cross-repository audit](https://github.com/d5vnphr62h-lang/rs760-for-fm1/blob/3c4fd89f486aed141ee18f5933672c0ddd0cd610/docs/validation/ROLAND_INTERSPECS_CROSS_REPO_AUDIT_2026-12-31.md) and its companion [Roland/Interspecs reconciliation note](https://github.com/d5vnphr62h-lang/rs760-for-fm1/blob/7bd6ed4406fba26ee3c2402c0fdfac1b1bd212a3/docs/architecture/interspecs-roland-s760-cross-project-reconciliation-2026-12-28.md).

## Current identity and evidence

- Roland PR #37 is Draft/open/unmerged at head `a815695d92539a6e2e0fa222f50807f31c18e743`.
- Its latest functional G2 diagnostic source is `fdec0e8845f3a7a0e5286c8ac9e0e8771c71662b`; the PR head is three documentation-only commits ahead.
- Exact-source G2 host run [#52868202363](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/52868202363) passed.
- Isolated PI32v2 diagnostic compile/link run [#52868202395](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/52868202395) passed.
- G1 parser run [#52868202452](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/52868202452) passed.

The two G2 records are added to the central evidence register, each tied to exact source SHA `fdec0e...` and explicit limitations. The older `a5cd4a67...` records remain historical and valid only for that older source. In particular, the old statement that the page queue/cache/consumer/directory modules are absent from current PR #37 is stale: those modules exist in the current Roland PR tree.

## Roland-specific architecture boundaries

- S7DR v1 is the directory/streaming-page format; its entries describe raw mono PCM16 page payloads, up to 512 frames / 1,024 bytes.
- S7PG v1 remains a separate self-describing sample-payload/import format.
- G2 compile/link and host tests do not prove live ISR integration, target atomicity, target runtime timing or physical playback.
- G3 paged PCM voice ownership remains a design contract; no page-handle lifecycle is implemented in the contiguous PCM engine.
- Physical storage mapping, safe flash allocation, V16 readback and firmware flash remain blocked pending separate owner-approved evidence.

## Shared-vs-project-specific disposition

Interspecs retains only reusable principles: generation-scoped validity, publish-after-validation, bounded handoff/backpressure, explicit ownership lifetime, real-time separation and evidence-layer separation.

Roland retains all implementation details and numeric constraints: S7DR/S7PG semantics, request-ring capacity, consumer drain bound, cache sizing, Dinghy startup/IRQ behavior, PI32v2 assumptions, storage adapter semantics, parser performance and page/voice ownership. These are not promoted to shared numeric requirements.

## Reconciliation status

This document is an index to Roland's authoritative audit, not a competing implementation specification. If future Roland commits change the source baseline or evidence status, update this document and the central evidence register from the new Roland exact-SHA record. Never infer a Roland hardware pass from central catalogue validation.

No Roland product source, firmware, physical storage, license or deployment was changed by this Interspecs update. No merge or flash was performed.


## Catalogue validation follow-up

The first PR validation run after adding the Roland evidence records, [run #52871334869](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/52871334869), failed in the central catalogue semantic step. The failure exposed pre-existing missing `runner_project` declarations in several executed catalogue entries and a missing explicit profile boundary in the Roland firmware-specific target entry. The Roland page entry also retained an obsolete source-presence limitation.

These catalogue defects were corrected in commit [35db6860611a249b56106de69dbba31e8c5acade](https://github.com/d5vnphr62h-lang/fm1-interop-specs/commit/35db6860611a249b56106de69dbba31e8c5acade):
- Added the actual runner repository to the affected FM1UNE, Interspecs, Moog and Roland executed-test entries.
- Updated `S760-PAGE-001` to the current Roland functional source SHA and removed the obsolete claim that the page-pipeline modules are absent from PR #37.
- Kept `S760-PAGE-TARGET-001` proposed as a full paged-audio/timing acceptance gate, while explicitly distinguishing the isolated G2 diagnostic build and identifying the Roland project-profile boundary.

A local semantic recheck of all 47 catalogue entries and 28 evidence records returned no errors. This is a source-level validation of the current JSON content, not a replacement for a fresh green GitHub Actions run. No fresh post-correction workflow result is claimed here.


The subsequent evidence-semantic run also exposed incomplete extended campaign metadata in three older target-build records (Moog, earlier Roland and FM1UNE) and the new Roland G2 record. These records were retained and completed with exact workflow-start timestamps, workflow/source revisions, artifact references, observed results and explicit reviewer dispositions in evidence-register commit `a171c47d0eaab6934a0a0d48b15738a9b48b5dde`. No test result or hardware claim was broadened.


## Evidence semantic validation follow-up

Central workflow run [#52871518454](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/52871518454) passed the catalogue structure and semantic steps, then failed the extended evidence-semantic step because four HARDWARE-BUILD records lacked required `campaign_details` and exact `observed_at` metadata. The affected records were three historical Moog/Roland/FM1UNE target-build records and the new Roland G2 isolated-probe record.

The missing metadata has now been supplied for all four records in evidence-register commit `a171c47d0eaab6934a0a0d48b15738a9b48b5dde`, using workflow-log start timestamps and retained artifact references. A subsequent source-level semantic recheck of all 28 records found no missing campaign fields, no missing observed timestamps, no unknown test references, and no project-scope errors. The evidence schema's required fields are also present in each record. **A fresh green GitHub Actions run after this correction has not yet been observed**, so the central workflow remains unconfirmed at the latest head.


## Final central validation result for the reconciled data

GitHub Actions [run #52871768844](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/52871768844) completed **SUCCESS** on the exact PR #19 data/catalogue head `30e0e2115f3027e8ba6b23abe01d479cf7c5acde`. All workflow steps passed, including central catalogue semantics, evidence-register schema, mapping/evidence semantic validation and the Python suite (**114/114**).

The validated data at that head contained 47 central catalogue entries and 28 evidence records. The latest subsequent changes to this audit document are documentation-only and do not change the validated catalogue, evidence register, schemas or validators. PR #19 remains Draft/open/unmerged.


## 2026-12-31 follow-up — FM-1 display-equipped G2 diagnostic

Roland PR #37 remains Draft/open/unmerged. The current Roland branch head after the documentation and diagnostic follow-up is `f4f31e77db5d78c14a8f83858b629a22c594f72a`. The functional source used by the new isolated build is exact commit `c0d94bb20d29944d2e2750fb472ae63216048940`.

The FM-1 display-equipped isolated PI32v2 probe compile/link workflow [#52961845342](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/52961845342) passed. The same exact PR head passed G1 parser workflow [#52961845356](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/52961845356) and G2 host workflow [#52961845351](https://github.com/d5vnphr62h-lang/rs760-for-fm1/actions/runs/52961845351).

The new exact-head target-toolchain build record is `s760.g2-lcd-isolated-target.52961845342` in the central evidence register. It retains the run and artifact references, observed timestamp, toolchain and source identity, hashes, expected/observed results, and explicit limitations.

- Artifact ID: `18329345232`.
- Artifact ZIP SHA-256: `713a077aa7f1da861ad65c64f180fcf8f0c3a19f4fd90436283220b3df864a1e`.
- ELF SHA-256: `e4492e5a365b505f6a9b68c65888fbfbcea94e16021b3517321b7cceeedee59b`.
- All 13 embedded SHA-256 manifest entries independently verified; undefined-symbol report empty.

Evidence remains **isolated target-toolchain compile/link only**. The LCD code has not been run on physical hardware. IRQ-1 is not invoked by `app_main()`; the readiness and shared-state checks still use probe-owned objects, not production G2 objects. No target execution, flash, merge, production app link, timing, physical playback or hardware acceptance is claimed. Roland remains authoritative for all project-specific evidence.


The subsequent Roland documentation-only audit update moved PR #37 to head `c4fcec7b9bee35f087bec2e3772765fde6e00edd`. The latest build run remains tied to exact head `f4f31e77db5d78c14a8f83858b629a22c594f72a`; the later changes only extend the audit/report documents and do not change the diagnostic source or workflow. The new current-head evidence record is preserved as `s760.g2-lcd-isolated-target.52962275914`. This Interspecs PR #19 branch currently carries the corresponding evidence-register update at head `62c60a312f09bb7abd4639e3b8cadc509d3f5d48`; its central validation is running and must not be called passed until GitHub reports success.


## Central evidence validation result

The evidence-register update containing both new Roland G2 display diagnostic records passed central Interspecs validation in [run #52962411470](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/52962411470) on data head `62c60a312f09bb7abd4639e3b8cadc509d3f5d48`. All workflow steps passed, including central catalogue semantics, evidence-register schema, mapping/evidence semantic validation and the Python suite (**114/114 tests**). The later commit `c8c29e27ee82b55d4800f632c673e9b41b802d4a` changes this reconciliation document only; the validated evidence-register content is unchanged.
