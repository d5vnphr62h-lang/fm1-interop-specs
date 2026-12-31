# Roland S-760 × FM-1 — authoritative downstream reconciliation

**Date:** 2026-12-31  
**Authority:** The Roland repository `d5vnphr62h-lang/rs760-for-fm1` is authoritative for Roland-specific source, implementation, tests, build evidence, architecture and hardware status. This Interspecs document is a secondary index only. If its snapshot is older or conflicts with Roland, the Roland record wins and this document must be corrected.

## Authoritative Roland audit

See the [Roland-local cross-repository audit](https://github.com/d5vnphr62h-lang/rs760-for-fm1/blob/3c4fd89f486aed141ee18f5933672c0ddd0cd610/docs/validation/ROLAND_INTERSPECS_CROSS_REPO_AUDIT_2026-12-31.md) and its companion [Roland/Interspecs reconciliation note](https://github.com/d5vnphr62h-lang/rs760-for-fm1/blob/efd17a63064378d6d13ee3d794ff435451442f0a/docs/architecture/interspecs-roland-s760-cross-project-reconciliation-2026-12-28.md).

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
