# Cross-project status comparison — Moog 55 / Roland S-760 / FM Tune

Date: 2026-12-28
Status: **DRAFT / SOURCE- AND CI-OBSERVED / NO IMPLEMENTATION AUTHORIZATION**.

Coordination plan: [cross-project reconciliation plan](https://github.com/d5vnphr62h-lang/fm1-interop-specs/blob/docs/fm1-firmware-research-cross-project-2026-12-27/docs/cross-project-reconciliation-plan-2026-12-28.md).

Project-local audit notes:
- [Moog 55](https://github.com/d5vnphr62h-lang/moog55/blob/docs/moog55-cross-project-audit-2026-12-28/docs/architecture/interspecs-moog55-cross-project-reconciliation-2026-12-28.md)
- [Roland S-760](https://github.com/d5vnphr62h-lang/rs760-for-fm1/blob/docs/s760-page-request-pipeline-contract-2026-12-28/docs/architecture/interspecs-roland-s760-cross-project-reconciliation-2026-12-28.md)
- [FM Tune / FM1UNE](https://github.com/d5vnphr62h-lang/fm1une/blob/docs/yin-detector-audit-2026-12-28/docs/architecture/interspecs-fm1une-recovery-and-detector-reconciliation-2026-12-28.md)

## 1. Executive conclusion

The three projects have moved forward, but each has a different integration bottleneck. They must not be forced into one common firmware branch or one generic queue/recovery implementation.

- **Moog 55:** engine/controller progress is host-tested and the exact PR #165 target package build job passed. The separate FM1Kit package/recovery audit was cancelled, and the 952 helper is not yet connected to the firmware app adapter. The candidate line also lacks 31 commits currently present on main, including WebPlayer/MIDI auto-selection and bundle updates.
- **Roland S-760:** PR #20's WebPlayer CC120/CC123 integration has exact-head browser/host evidence, but that branch is 98 commits behind current main and diverges from the newer firmware pipeline. PR #37 is the current main-based page-pipeline line and its exact-head host tests pass; the target-link result cited in its description belongs to a different source commit whose key source blobs differ. It needs a fresh target link on current PR #37 HEAD.
- **FM Tune:** PR #54 detector parity/benchmark/CodeQL and PR #24 isolated PI32v2 bring-up are separately CI-proven. Neither is a complete firmware-first FM Tune image. PR #24's plan describes the WebPlayer as the functional reference, which conflicts with the owner's later direction that firmware/portable core is the source of truth and the WebPlayer is its emulator/conformance client.

## 2. Current default-branch identities

| Repository | Current main SHA | Main's latest commit summary |
|---|---|---|
| moog55 | 1d26a9df839d86fc3f7d576098d504b62ca99c76 | Keep FM-1 MIDI monitor compact by default (#119) |
| rs760-for-fm1 | 04d502291ac5858332b512bccf198064a9c63f97 | Add manual Pages deploy workflow for S-760 alpha |
| fm1une | 2035c11f2052770407b55ef7798ac24e2ec57fc4 | Define FM Tune runtime ownership review |
| fm1-interop-specs | bab2aa2cd9e2d96e60b7646f365846cc4baa2e08 | Record Phase A PR integration state |

These are current branch refs observed during this audit, not a claim that all open PRs are based on them.

## 3. Moog Modeler 55

### 3.1 Candidate graph and branch divergence

- PR #150: Draft/open, head 8d22de188c2a014ef45703990b289ca45b04b434, base audit/m55-user-patch-harness. Exact-head host validation #52350698198 PASS and persistence harness #52350698124 PASS; no exact-head target workflow run was returned.
- PR #163: Draft/open, head 2cac52e8f04b13afb2f4336f97abd450e0bdc771, based on an earlier PR #150 candidate snapshot.
- PR #165: Draft/open, head cb5c1a568ba79fda11b37b8fd6b179dce8cd79ce, stacked on PR #163.
- PR #165 is 19 commits ahead of PR #163. PR #150's current head is one documentation commit ahead of the SHA used as PR #163's base.
- Compared with current main, PR #150's candidate line has 725 commits not in main and is missing 31 main-side commits. PR #165 has 766 commits not in main and is also missing those 31 main-side commits.

The 31 main-side commits include FM1LINK sole-input auto-selection, preservation/migration of explicit no-input choice and standalone WebPlayer source/bundle updates. They need a deliberate source-level reconciliation before the candidate can be considered current.

### 3.2 Exact-head CI

| PR/head | Workflow | Result |
|---|---|---|
| #163 / 2cac52e... | host validation #52343193408 | PASS |
| #163 / 2cac52e... | target workflow #52343193467 | target job PASS; FM1Kit audit job CANCELLED |
| #165 / cb5c1a5... | host validation #52355139135 | PASS |
| #165 / cb5c1a5... | persistence harness #52355139033 | PASS |
| #165 / cb5c1a5... | target workflow #52355139103 | target job PASS; FM1Kit audit job CANCELLED |

PR #165 package SHA-256: 223e28a1ebc15cb37036327fa65396328fe0a94b20721b1543f4d6be4a8ace69. Package size: 616,895 bytes. The target package build is proven on exact head; the complete target workflow is not green because the separate FM1Kit audit job was cancelled. Older successful FM1Kit audit evidence on commit c34bc3a9574aeda7fa826898dac6ed3a1d7c1c96 is not exact-head evidence for PR #163 or #165.

### 3.3 Engineering conclusion

The 952 helper and permanent 911 regressions are host-tested. M55_EVT_NOTE_PITCH is in the target-built engine and allows mono pitch handoff without re-triggering the 911 envelope. The standalone m55_952_ctrl.c helper is not yet linked into the app firmware; app/MIDI adapter and opt-in config are still missing. Therefore the feature is not complete on the physical FM-1.

Next: reconcile the 31 main-side commits, complete the exact-head FM1Kit audit, then integrate and test the app adapter while preserving default OFF and all factory patch OFF states. No merge or flash.

## 4. Roland S-760 × FM-1

### 4.1 Two diverged lines

- PR #20: Draft/open, exact head 888fcec53568ab2e94120504d6da7ad2a83a93ad, base work/s760-note-ownership. It combines PR #14–#19 WebPlayer/app changes, including session/port/channel-scoped CC120/CC123 behavior and 17 real-app scenarios.
- PR #37: Draft/open, exact head a28756f7e9f9852da4381b793924f3b0f5850879, based on current main. It contains the page-request pipeline, parser, queue/consumer, readiness and target-link proof plan.
- PR #20 is 98 commits behind current main. Main-side commits include the audio-command SPSC queue, target probes, S7PG parser and PI32v2 link/memory work.
- PR #37 is 11 commits ahead of current main and has a much closer current-main relationship.
- PR #20 and #37 diverge: PR #37 has 109 commits not in PR #20; PR #20 has 252 commits not in PR #37.

### 4.2 Exact evidence and non-transferability

- PR #20 workflow #51790273211 PASS on exact head; PR description records 98/98 unit tests, 12/12 browser tests and 17/17 real-app scenarios. No physical FM-1, phone or real CD-ROM sample test.
- PR #37 exact-revision host workflow #52354835612 PASS on exact head a28756f7e9f9852da4381b793924f3b0f5850879.
- Target-link run #304 / #52333889532 passed on source commit a5cd4a67a901b884a444a4987e9e725ccf9b7b80, not on current PR #37 head.
- Current PR #37 head has different blobs for s760_sample_page.c, s760_sample_page.h, s760_fm1_app.c and s760_pcm.c than the #304 target-link source. Therefore #304 is historical evidence for its exact source snapshot, not current PR #37 target-link proof.
- Current PR #37 app_audio() remains deliberately silent. Page request/consumer/parser target probes do not prove live PCM playback integration.

### 4.3 Engineering conclusion

Keep PR #37 as the current main-based firmware/page-pipeline line. Preserve PR #20's tested browser CC120/CC123 and note-owner behavior as a feature source, but do not merge the entire old branch over current main. Reconcile those app changes into the newer line through a source-level diff and targeted tests. Re-run PI32v2 target link on exact current PR #37 HEAD, then separately prove live page publication, voice pinning, storage adapter and physical playback.

## 5. FM Tune / FM1UNE

### 5.1 Current branches

- PR #24: Draft/open, head 414ece226c52731a5f8bc5f74d12f60cdc111af2. Firmware-first architecture and isolated PI32v2 bring-up proof.
- PR #54: Draft/open, head 314686c12b51a46fef72e20b38cf05e47268963f. Lag-bounded/decimated YIN C/JS candidate.
- PR #59: Draft/open, head 45c158a3a255ae3f051c3481dd7d2c229a02fff8. MIDI note ownership scoped by input port/channel.
- PR #60: Draft/open, head a2879aad6cbc72b938ddc2d66687dc881584a5ef. Capability-aware WebPlayer audio output routing, stacked on PR #59.
- PR #61: Draft/open, head 1f56d2be730931fbf9705902afa5e2cde8feecd7. Shared verification method and F0/F1 roadmap.
- PR #24 and PR #54 each differ from current main by one commit on the main side. Their feature histories diverge: PR #54 has 207 commits not in PR #24; PR #24 has 55 commits not in PR #54.

### 5.2 Exact CI status

- PR #24: WebPlayer checks #52181314182 PASS; CodeQL #52181314159 PASS; WebPlayer CI #52181314158 PASS; isolated PI32v2 bring-up probe #52181314233 PASS.
- PR #54: WebPlayer CI #51705654818 PASS; decimated YIN O2 benchmark #51705649103 PASS, including ASan and UBSan jobs; CodeQL #51705649093 PASS.
- PR #59: WebPlayer CI #52137818968 PASS; WebPlayer checks #52137818905 PASS; CodeQL #52137818849 PASS.
- PR #60: WebPlayer CI #52165171892 PASS; CodeQL #52165171895 PASS.

PR #24's target bring-up is an isolated platform probe and deliberately does not import dsp-core or Fm1FirmwareRuntime. It does not prove a full FM Tune target image, live audio path or physical device behavior. PR #54 has host parity, benchmark and static-analysis evidence, but no target firmware build or physical validation.

### 5.3 Owner architecture decision conflict

PR #24's FIRMWARE_FIRST_FEATURE_PARITY_PLAN.md calls the WebPlayer the functional reference implementation and the F1 feature-inventory baseline. That wording conflicts with the owner's later firmware-first decision: the portable firmware core and versioned product contract are the source of truth; the physical firmware is the primary product implementation; the WebPlayer is its emulator/conformance client. Preserve PR #24's feature-parity invariant, but revise the authority model before F1 inventory is frozen. Do not implement the current wording as-is.

### 5.4 Engineering conclusion

Keep Option B as the owner-approved detector baseline. PR #54 remains a separate candidate, not an automatic replacement. Integrate the detector into the firmware-first line selectively after platform bring-up, target memory/WCET, scheduling and audio-ingress contracts are defined. PR #59/#60 host adapter behavior should be reconciled into the same versioned event/parameter contract, with hardware and mobile route validation separate.

## 6. Interspecs central status

- PR #19, central validation hub: Draft/open, head e16425837dfbc7a150875ecb8de9de39cda2e93a. The exact-head workflow #52355553336 passed its schema-and-vector-catalogue job. The machine-readable catalogue contains 31 test entries; its central preflight classifies test readiness but does not execute downstream product suites.
- PR #20, reusable firmware engineering research and cross-project reconciliation: Draft/open, documentation-only. The reconciliation plan is on branch docs/fm1-firmware-research-cross-project-2026-12-27 and has been updated with this comparison.
- The PR #19 evidence-register JSON currently has 15 records and only two downstream Roland records from an older exact merge commit. It does not yet contain the current exact-head Moog #165, Roland #37 page-pipeline, or FM Tune #24/#54 evidence. The central inventory also has an earlier queued-status note for Moog FM1Kit audit; the later exact-head workflow shows that job was cancelled. This is a central traceability gap to fix before treating the register as a live dashboard.
- Central fixture/schema CI passing is not downstream project CI, target build, physical USB/BLE, or firmware acceptance.

## 7. Cross-project decision matrix

| Topic | Moog 55 | Roland S-760 | FM Tune |
|---|---|---|---|
| Main integration bottleneck | App adapter/config integration plus main-branch reconciliation | Reconcile old WebPlayer branch with current firmware pipeline; refresh exact target link | Align architecture authority and selectively integrate detector into firmware-first core |
| Strongest current evidence | Exact-head host + persistence + target package job | Exact-head host page-pipeline tests; older exact-source target-link pass | Exact-head YIN host parity/benchmark/sanitizers; separate isolated target bring-up |
| Important missing evidence | Completed FM1Kit audit, app-linked controller, physical FM-1 mapping | Current-head target link, live PCM/page integration, physical storage/playback | Full target DSP integration, target WCET/RAM, physical audio/iPhone/Android tests |
| Shared reusable principle | Source identity, bounded critical release, queue topology | Generation-scoped stale request rejection, publish-after-validation | Session-generation isolation, bounded callback handoff |
| Do not copy | YIN detector recovery or Roland page cache | M55 note-owner token or FM Tune PCM reset | M55 panic policy or Roland page retry/cache policy |

## 8. Recommended order of work

1. Resolve the FM Tune firmware-source-of-truth wording before F1 inventory or new implementation.
2. Refresh the Moog exact-head FM1Kit audit, then reconcile main-side WebPlayer/MIDI commits before app-adapter work.
3. Treat Roland PR #37 as the firmware pipeline base, reapply PR #20's useful WebPlayer behavior selectively, and re-run target link on exact current head.
4. Add current project runs and corrected statuses to the Interspecs central evidence register; keep every record bound to exact commit, workflow and limitations.
5. Only after those status corrections, prepare implementation-sized PRs with explicit project-owner approval. No merge or flash is implied.

## 9. Governance

This is a documentation/status comparison only. No product source, tests, PR metadata, firmware, physical storage, hardware, deployment or license was changed by this document. No branch was merged and no firmware was flashed.

## 10. Post-update branch-head correction — latest Roland and Interspecs refs

### 10.1 Roland PR #37 advanced again

PR #37's current branch head is now 2384775f6ec37b4d5777f2da1e0e2f432ff34567. It remains Draft/open and based on main. This head includes the 512-page parser benchmark, workflow wiring and the latest documentation reconciliation.

Workflow #52360495383 passed on the immediately preceding PR head a14fb222cb941ee5de98b760661d51cfc033a448. The workflow explicitly checks out source commit a5cd4a67a901b884a444a4987e9e725ccf9b7b80 into a separate source directory for queue/consumer/directory tests. It therefore validates the workflow/test harness against that pinned old source, not the current PR #37 production source files. The benchmark file is taken from the PR branch, but the production directory parser linked into it is from the a5cd checkout.

The 512-page benchmark reports 7,958 heapsort comparator calls plus 511 adjacent checks versus the existing 130,816 pair-comparison bound. This is host-only characterization of benchmark logic; it is not current production-parser timing or PI32v2 WCET. Production parser/API/workspace remains unchanged. Current PR #37 head 238477 has no new workflow run after the documentation-only commit.

### 10.2 Interspecs PR #19 branch head

PR #19's central validation-hub branch is now at 0bff9d32ff6017981a67e01e9c8f09164049c165 after the documentation-only current-status corrections. Workflow #52355553336 passed on the preceding code/test head e16425837dfbc7a150875ecb8de9de39cda2e93a. No new workflow was returned for the documentation-only updates. The 31-entry catalogue and central preflight remain validated on the earlier code/test head; the new documentation itself is not a new downstream CI result.

PR #20's cross-project engineering-research branch includes the status comparison and latest reconciliation plan update; it remains documentation-only and does not claim to execute product suites.



## 11. Roland status reconciliation — 2026-12-31

The earlier Roland snapshot and PR #37 source-presence note in this comparison are historical. The authoritative current Roland audit is [ROLAND_INTERSPECS_CROSS_REPO_AUDIT_2026-12-31.md](https://github.com/d5vnphr62h-lang/rs760-for-fm1/blob/3c4fd89f486aed141ee18f5933672c0ddd0cd610/docs/validation/ROLAND_INTERSPECS_CROSS_REPO_AUDIT_2026-12-31.md).

- PR #37 current head: `7bd6ed4406fba26ee3c2402c0fdfac1b1bd212a3`, Draft/open/unmerged.
- Latest functional G2 diagnostic source: `fdec0e8845f3a7a0e5286c8ac9e0e8771c71662b`; three later commits are documentation-only.
- G2 host run #52868202363 and isolated PI32v2 diagnostic compile/link run #52868202395 passed on the exact functional source baseline and are now recorded in the central evidence register.
- The isolated target build is not a full production application link or target-runtime/hardware proof.
- Current PR #37 contains the queue, consumer, cache and directory modules. Older central text stating that they are absent applies only to its older source snapshot and is superseded for current PR #37.
- S7DR/S7PG semantics, G3 voice/page ownership, target IRQ details and physical storage gates remain Roland-owned.

The Interspecs evidence register update is [commit 4250a9893eb1a92da730a16609d26d532b512a49](https://github.com/d5vnphr62h-lang/fm1-interop-specs/commit/62f1937d31c7eeb6c828fd8a545aa5bbf5077e6e). The Interspecs-side authoritative index is [commit de4ec6502b72a24d69ab82ff89f481d369035cee](https://github.com/d5vnphr62h-lang/fm1-interop-specs/commit/9433f4adc2a74d7baefe9b71d7c31c2096c17ffe).



The Roland audit added two documentation-only commits after the earlier `a815695...` snapshot. Current PR #37 head is `7bd6ed4406fba26ee3c2402c0fdfac1b1bd212a3`; functional G2 source remains `fdec0e8845f3a7a0e5286c8ac9e0e8771c71662b`. The current head is six documentation-only commits ahead of that functional source. No Roland product-code change is implied.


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


The Roland PR #37 audit was extended after the run above; its current documentation head is `c4fcec7b9bee35f087bec2e3772765fde6e00edd`. The current-head G2 display diagnostic build itself was verified on the immediately preceding exact branch head `f4f31e77db5d78c14a8f83858b629a22c594f72a` by run #52962275914, and later changes are documentation-only. The corresponding central evidence-register record is `s760.g2-lcd-isolated-target.52962275914`; central validation of the updated PR #19 register is still pending.

The central Interspecs evidence-register validation has now completed successfully: [run #52962411470](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/52962411470) passed all workflow steps, including evidence schema/semantic validation and **114/114 Python tests**, on data head `62c60a312f09bb7abd4639e3b8cadc509d3f5d48`. The later PR #19 reconciliation-document-only commit does not alter the validated evidence register. The new exact-current Roland build record `s760.g2-lcd-isolated-target.52962275914` is therefore validated centrally as a scoped compile/link record, not as hardware-runtime evidence.
