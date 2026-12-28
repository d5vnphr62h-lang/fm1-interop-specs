# Downstream findings placement register — 2026-12-28

**Status:** Documentation index only. No product adoption or implementation approval.

## 1. Placement rule

Use this repository for:
- generic USB-MIDI 1.0 / BLE-MIDI interoperability;
- normalized MIDI transport boundaries;
- generic SysEx framing and reassembly proposals;
- reusable generic test vectors and conformance procedures;
- transport measurement methodology;
- cross-project engineering principles that remain valid independent of a product's DSP, UI or firmware implementation.

Use the owning product repository for:
- product-specific DSP and audio signal paths;
- physical key/button/encoder mappings;
- target app entrypoint and ISR/task integration;
- platform/BSP queue details and hardware input behavior;
- runtime/workspace ownership for a particular engine;
- product memory maps, linker regions, RAM placement and CPU scheduling;
- product-specific MIDI semantics, patch/sample formats and acceptance tests.

A finding must not be copied here merely because it was discovered while working on a downstream project. Transfer only the general principle, and link to the project-owned source note where useful.

## 2. Current FM1UNE-specific documentation

Repository: [d5vnphr62h-lang/fm1une](https://github.com/d5vnphr62h-lang/fm1une)

Documentation branch: `architecture/interspecs-runtime-ownership-2026-12-27`

The following findings are intentionally retained in FM1UNE, not copied into this generic repository:

- [CPU0 control-event and DSP snapshot handoff proposal](https://github.com/d5vnphr62h-lang/fm1une/blob/architecture/interspecs-runtime-ownership-2026-12-27/docs/architecture/FM1UNE_CPU0_CONTROL_EVENT_AND_DSP_SNAPSHOT_HANDOFF_CONTRACT_PROPOSAL_2026-12-28.md)
  - Project-specific ownership proposal for FM1UNE's `Fm1FirmwareRuntime`, control events and callback-boundary snapshot adoption.
- [FM-1 input producer and event-queue platform audit](https://github.com/d5vnphr62h-lang/fm1une/blob/architecture/interspecs-runtime-ownership-2026-12-27/docs/architecture/FM1UNE_CPU0_INPUT_PRODUCER_AND_EVENT_QUEUE_PLATFORM_AUDIT_2026-12-28.md)
  - Exact pinned fm1-base/Felucca source findings about physical key events, encoders, USB/TRS MIDI and BLE MIDI queue contexts and capacities.
- [CPU0 audio adapter ownership and RAM/CPU1 integration constraints](https://github.com/d5vnphr62h-lang/fm1une/blob/architecture/interspecs-runtime-ownership-2026-12-27/docs/architecture/FM1UNE_CPU0_AUDIO_ADAPTER_OWNERSHIP_AND_RAM_CPU1_INTEGRATION_CONSTRAINTS_2026-12-28.md)
- [CPU0 input event-loss and control-handoff test plan proposal](https://github.com/d5vnphr62h-lang/fm1une/blob/architecture/interspecs-runtime-ownership-2026-12-27/docs/architecture/FM1UNE_CPU0_INPUT_EVENT_LOSS_AND_CONTROL_HANDOFF_TEST_PLAN_PROPOSAL_2026-12-28.md)
  - FM1UNE-only host-model, physical key, button, encoder, USB/TRS MIDI, BLE-MIDI and callback handoff test proposal; no tests have been executed.
  - FM1UNE-specific app_render ownership, callback context, RAM-code/API conflict and CPU1 integration constraints.
- [Pinned linker-region and memory placement audit](https://github.com/d5vnphr62h-lang/fm1une/blob/architecture/interspecs-runtime-ownership-2026-12-27/docs/architecture/FM1UNE_CPU0_ADAPTER_PINNED_LINKER_REGION_AND_MEMORY_PLACEMENT_AUDIT_2026-12-28.md)
  - Exact FM1UNE candidate memory-region and DMA-span analysis.

These are source-inspected proposals/audits, not target hardware validation. They do not change the generic v0.3 protocol and do not imply FM1UNE has adopted v0.3.

## 3. Moog Modeler 55 and Roland S-760

The following remain in their owning repositories:
- Moog Modeler 55: System 55-oriented engine, duophonic direction, M55 runtime and panel-control contracts, stereo/DSP and target performance tests.
- Roland S-760 × FM-1: sampler hierarchy, sample/partial ownership, external sample host, ZIP/WAV validation, S7 SysEx and sample-slot transfer safety.

This register does not assert that any new product-specific proposal has been implemented or that any downstream PR is merged. Where a project-specific finding needs to be transferred, create a clearly labelled draft in that project's own documentation directory and update this register with a link only after verifying the file and commit.

## 4. Adoption boundary

A product may later choose to adopt a generic protocol or test contract, but that requires a separate proposal in the product repository that names:
- exact spec version and commit;
- exact scope adopted (transport only, framing only, or application semantics);
- product-specific adapter and parser tests;
- product-specific failure/recovery behavior;
- target and hardware acceptance criteria;
- explicit owner approval.

This repository does not automatically create dependencies or authorize writes in downstream projects.

## 5. WebPlayer-to-firmware transfer principle and project audits

The generic finding is recorded in [WebPlayer-to-firmware transfer principle](https://github.com/d5vnphr62h-lang/fm1-interop-specs/blob/docs/interop-evidence-test-proposals-2026-12-28/docs/WEBPLAYER_TO_FIRMWARE_TRANSFER_PRINCIPLE_2026-12-28.md).

**Core rule:** transfer validated behavior, semantic contracts and deterministic evidence—not browser architecture by default. Each product must independently classify its WebPlayer components as portable, target-adapted, host-only, deferred or unresolved. Host/WASM tests and browser performance do not establish FM-1 target timing, memory fit or physical control behavior.

Project-specific audit proposals:

- **FM1UNE / FM Tune** — [WebPlayer-to-firmware transfer audit proposal](https://github.com/d5vnphr62h-lang/fm1une/blob/architecture/interspecs-runtime-ownership-2026-12-27/docs/architecture/FM1UNE_WEBPLAYER_TO_FIRMWARE_TRANSFER_AUDIT_PROPOSAL_2026-12-28.md). Reconciles the firmware-first direction with the earlier feature-parity plan and defines DSP, audio ingress, runtime ownership, transport and physical-control checks.
- **Moog Modeler 55** — [WebPlayer-to-firmware transfer audit proposal](https://github.com/d5vnphr62h-lang/moog55/blob/docs/webplayer-firmware-transfer-audit-2026-12-28/docs/M55_WEBPLAYER_TO_FIRMWARE_TRANSFER_AUDIT_PROPOSAL_2026-12-28.md). Evaluates the System 55/duophonic product direction, DSP portability, real-time target budget and physical FM-1 controls. The eight-voice direction remains on HOLD.
- **Moog Modeler 55 independent-audit reconciliation** — [Gemini audit reconciliation and verification backlog](https://github.com/d5vnphr62h-lang/moog55/blob/docs/webplayer-firmware-transfer-audit-2026-12-28/docs/M55_GEMINI_INDEPENDENT_AUDIT_RECONCILIATION_2026-12-28.md). Separates Gemini's unverified inventory/hypotheses from source-confirmed findings. Adds exact PR #129/#134 head and CI evidence, corrects the filter operation count and noise PRNG description, distinguishes the standalone 911 primitive from the production ADSR, confirms validator/planner versus renderer status, and preserves the M55 eight-voice HOLD.
- **Cross-project lesson from the M55 audit** — [Cross-project WebPlayer transfer lessons](https://github.com/d5vnphr62h-lang/fm1-interop-specs/blob/docs/interop-evidence-test-proposals-2026-12-28/docs/CROSS_PROJECT_WEBPLAYER_TRANSFER_LESSONS_FROM_M55_AUDIT_2026-12-28.md). Records only reusable principles: audit provenance, per-feature portability classification, contract transfer, realtime resource contracts, physical-interface parity, the evidence ladder, and separate proof layers for UI catalogue, patch model, DSP primitive, production renderer and native target. M55-specific flash IDs and implementation claims are intentionally excluded.
- **Roland S-760 × FM-1** — [WebPlayer-to-firmware transfer audit proposal](https://github.com/d5vnphr62h-lang/rs760-for-fm1/blob/docs/rs760-firmware-conversion-roadmap-2026-12-27/docs/RS760_WEBPLAYER_TO_FIRMWARE_TRANSFER_AUDIT_PROPOSAL_2026-12-28.md). Separates the host-side sample-library/editor role from native PCM playback, sample residency, bounded storage and physical sampler controls.

All project documents are proposals/audit plans, not completed audits or implementation approvals. Their contents are not interchangeable, and none authorizes code changes, merges, firmware flashing, deployment or license changes.


### 5.1 Physical interface, display and update/recovery audit

- **Moog Modeler 55 — physical FM-1 audit:** [M55 FM-1 physical panel, display and update/recovery audit](https://github.com/d5vnphr62h-lang/moog55/blob/docs/webplayer-firmware-transfer-audit-2026-12-28/docs/M55_FM1_PHYSICAL_PANEL_DISPLAY_AND_RECOVERY_AUDIT_2026-12-28.md). Product-specific source reconciliation of PR #160 physical controls, 240×240 TFT/canvas, static pool cost, package audit, dual-flash declarations, storage and inherited update/recovery path. Exact-head host validation, target package and FM1Kit static audit passed; physical panel, both flash variants, persistence and recovery remain hardware-pending.
- **Cross-project physical interface and update-chain principle:** [Cross-project physical interface, display and update-chain contracts](https://github.com/d5vnphr62h-lang/fm1-interop-specs/blob/docs/interop-evidence-test-proposals-2026-12-28/docs/CROSS_PROJECT_PHYSICAL_INTERFACE_DISPLAY_AND_UPDATE_CHAIN_CONTRACTS_2026-12-28.md). Generic control-mapping completeness, relative-encoder semantics, display-driver contract, package/update/recovery chain and evidence separation. No M55 JEDEC IDs, offsets or hardware-specific mapping are elevated into the generic contract.

These additions are documentation/audit records only. They do not authorize product code changes, test execution on hardware, PR updates, merges, firmware flashing, deployment or license changes.


### 5.2 Pinned BLE dependency and long-duration diagnostic risk

- **Moog Modeler 55 — pinned fm1-base own-BLE issue:** recorded in the [M55 physical panel, display and update/recovery audit](https://github.com/d5vnphr62h-lang/moog55/blob/docs/webplayer-firmware-transfer-audit-2026-12-28/docs/M55_FM1_PHYSICAL_PANEL_DISPLAY_AND_RECOVERY_AUDIT_2026-12-28.md). An upstream issue reports a diagnostic stack-buffer overflow at the exact fm1-base SHA pinned by the M55 build; the maintainer says a bounded fix was applied to upstream main, but the M55 immutable pin remains the reported SHA. This is an upstream-issue-reported dependency risk, not a confirmed M55 hardware failure. Exact fixed SHA comparison and M55 long-duration BLE validation remain pending.
- **Generic lesson:** [Cross-project physical interface, display and update-chain contracts](https://github.com/d5vnphr62h-lang/fm1-interop-specs/blob/docs/interop-evidence-test-proposals-2026-12-28/docs/CROSS_PROJECT_PHYSICAL_INTERFACE_DISPLAY_AND_UPDATE_CHAIN_CONTRACTS_2026-12-28.md) now includes long-duration dependency diagnostic testing and the rule that an upstream fix does not update an older product pin.

No dependency pin, code, tests, PR, firmware or hardware was changed.


### 5.3 Upstream fix confirmation for fm1-base issue #131

- The M55 audit recovered the issue's final maintainer comment: Charles Vestal confirms that the bounded `put_dec_n` / `put_c` patch was applied to upstream `main`, covering both the BLE diagnostic line and the second calibration-log line. The contributor's exact patch is [commit 6755d1f](https://github.com/yodalf/erik37/commit/6755d1f302f2cee6455ab0ff8c13c7e82e4afabd); maintainer confirmation is in [issue #131](https://githubhelp.com/charlesvestal/fm1-base/issues/131).
- M55 remains pinned to the pre-fix SHA `aa9042691c1a51c9c0360a708e9f94196cbd4e8b`. The exact upstream fix commit SHA has not yet been recovered for a candidate dependency update. No downstream adoption is implied.


### 5.4 M55 BLE diagnostic path is enabled by configuration

The M55 candidate selects `ble_stack = "own"` and does not set `ble_diag = false`; fm1-base documents its own-stack diagnostics as enabled by default. Thus issue #131 is configuration-relevant to the inspected M55 candidate. No workaround or dependency change was made.
