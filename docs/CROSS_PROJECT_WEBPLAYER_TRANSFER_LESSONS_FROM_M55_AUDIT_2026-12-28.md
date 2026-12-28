# Cross-project transfer lessons from the M55 independent audit

**Date:** 2026-12-28  
**Status:** Cross-project DESIGN GUIDANCE / proposal only. Not a product specification, implementation mandate, owner approval or target certification.  
**Input:** Gemini's independent M55 WebPlayer-to-firmware audit, supplied by the project owner.  
**Scope:** General lessons suitable for FM1UNE, Moog Modeler 55 and Roland S-760 × FM-1. Product-specific conclusions remain in their own repositories.

## 1. Audit provenance is part of the evidence

An independent review that cannot retrieve the live WebPlayer or inspect the current repository checkout must say so explicitly. Its feature inventory and technical conclusions remain hypotheses or historical-audit references until reconciled against:
- exact repository, branch and commit;
- exact source files/blob SHAs;
- production call graph and shipped/deployed artifact;
- pinned platform, BSP and toolchain;
- target build and physical measurements, where relevant.

Mentioning a filename, PR number or prior audit is not equivalent to inspecting the current source. Keep source-confirmed, historical-artifact, design-hypothesis, unresolved and hardware-pending claims separate.

## 2. Use a layered portability classification

The M55 review's practical classification can be generalized as:
- **PORTABLE:** behavior, algorithm, data model or source candidate that is independent of browser services, subject to target review;
- **ADAPT:** behavior is retained but needs a native platform/HAL/input/display/storage/audio adapter;
- **HOST-ONLY:** browser/desktop editor, visualization, PWA, service worker, rich graph editor or development convenience;
- **DEFERRED:** valid feature, but not in the initial target budget or acceptance baseline;
- **UNRESOLVED:** implementation or feasibility is not established by available source evidence.

This is a per-feature classification, not a label for an entire WebPlayer. A single feature may contain a portable algorithm, a firmware adapter and a host-only editor.

## 3. Transfer contracts, not browser architecture

The transferable unit is normally validated behavior:
- parameter meaning and ranges;
- state transitions and lifecycle;
- event ordering, note ownership and cancellation;
- failure, overflow, reconnect and recovery semantics;
- deterministic reference vectors and expected outputs;
- data formats and validation rules.

Do not assume direct portability of DOM/CSS/SVG, browser event loops, WebAudio callbacks, Web MIDI, browser storage, service workers, browser permissions, worker message ordering or garbage-collected memory assumptions.

A WASM build can help compare shared DSP behavior between host and browser, but it does not establish native firmware timing, memory fit, ISR safety, peripheral behavior or physical parity.

## 4. Native real-time architecture needs explicit resource contracts

For each product, define and verify:
- callback/ISR ownership and worst-case deadline;
- bounded work and explicit state ownership;
- immutable or otherwise safe configuration publication;
- queue capacity, overflow policy and recovery behavior;
- static/caller-owned workspace sizes and lifetime;
- RAM, stack, DMA, pool and code-placement requirements;
- slow I/O, display, persistence and logging outside the real-time path.

“Zero malloc in the callback” is useful but insufficient: it does not prove no blocking, bounded execution, safe cross-context access, adequate memory or correct DMA placement.

A host SPSC queue or C11 atomic implementation is only a candidate until the exact target compiler, interrupt model and memory-ordering behavior are verified.

## 5. Physical interface parity is a separate acceptance axis

A browser interface can expose more controls than the FM-1. Each product must define the disposition of every feature and map all required physical keys, buttons, encoders and display elements to meaningful, testable behavior. Host-only editing may remain available, but its state synchronization and failure semantics must be explicit.

Display geometry, controller offsets, rotation, color format, refresh strategy and input event semantics must be verified against the actual hardware/BSP rather than copied from a browser preview.

## 6. Storage and recovery are product-level compatibility contracts

The M55 audit illustrates that firmware storage is not merely a replacement for browser `localStorage`. Flash identification, supported hardware revisions, unknown-device behavior, page/erase boundaries, atomic records, power-loss recovery and every stage of the update/rescue chain may matter.

The general rule is transferable; the particular M55 chip IDs, flash layout and JEDEC table are not. Each product must use its own authoritative hardware and recovery contract. Unknown or unsupported storage hardware should fail safely before destructive operations.

## 7. Evidence ladder

Keep these evidence classes distinct:
1. WebPlayer/host behavior and tests;
2. exact-source portability review;
3. host-native tests and sanitizers;
4. exact target compile/link and generated-code inspection;
5. target memory/timing/DMA measurements;
6. physical input, display, audio, transport and recovery acceptance.

No earlier class substitutes for a later one. Every result should name the exact source SHA, toolchain/platform pins, build configuration, test procedure and observed outcome.

## 8. Product-specific application remains separate

- **FM1UNE:** apply to DSP numerical parity, browser audio ingress versus native audio paths, runtime/workspace ownership, callback deadlines, MIDI/input queues, reconnect generations and physical controls.
- **Moog Modeler 55:** apply to System 55/duophonic sound-path scope, oscillator/filter/envelope portability, graph/render integration, target CPU/RAM budget, dual-flash recovery and physical controls.
- **Roland S-760 × FM-1:** apply to sampler object hierarchy, PCM playback, sample residency/cache, external library workflows, storage limits and physical sampler controls.

This document does not resolve any of those product-specific questions. Findings, source references, test vectors and acceptance criteria must be authored and reviewed in the relevant product repository.

## 9. Source audit: catalogue, primitive, renderer and target are different layers

The M55 source reconciliation exposes a reusable inventory rule. Do not treat a visible module, saved patch object, standalone DSP primitive, validator or passing unit test as proof that the production renderer executes that feature.

For every feature, record its status independently at these layers:

1. **UI/catalogue:** does the editor display the module or control, and what does its label actually promise?
2. **Patch/data model:** can the feature be represented and persisted, or is the displayed connection synthesized from parameters/defaults?
3. **DSP primitive:** does an algorithm or module implementation exist, and what tests exercise it?
4. **Production render path:** does the actual public render entry point call the implementation and consume the persisted state/graph?
5. **Native target adapter:** is there a firmware entry point, peripheral/control mapping and target-safe resource contract?
6. **Evidence:** which exact commit and test/build/measurement proves each layer?

A graph validator/planner proves that graph data can be checked and ordered. It does not prove that either production audio renderer executes the graph. Similarly, a standalone envelope/filter/effect primitive and its unit tests do not prove that the product's active render path uses it.

Keep source-level operation counts separate from performance measurements. Counting math operations from a pinned source revision can correct a rough estimate and identify hotspots, but it does not establish cycles, worst-case execution time, deadline margin or target feasibility. Those require the exact compiler, optimization flags, libm, build configuration and target measurement.

Finally, pin every audit to the exact branch and commit. Draft PRs may contain separate partial implementations, diverge from each other and pass independent host CI without forming one integrated candidate. Record merge ancestry/divergence and test each claim against the branch that actually contains the relevant source.

## 10. Governance

Cross-project documentation only. No product code, branches outside the documentation branches, PRs, firmware, deployment, licenses or hardware were changed. No implementation or flashing is authorized.


## 11. Physical panel, display and update/recovery chain

The reusable extension is recorded in [Cross-project physical interface, display and update-chain contracts](CROSS_PROJECT_PHYSICAL_INTERFACE_DISPLAY_AND_UPDATE_CHAIN_CONTRACTS_2026-12-28.md). The key points are:

- enumerate every physical key, button, encoder, pot, LED and display function, with a per-mode mapping and explicit inactive/reserved disposition;
- treat relative encoder deltas, single-reader ownership and mode-transition draining as part of the input contract; do not infer encoder push switches;
- validate the actual display controller, initialization, pixel format, bus speed, DMA ownership, tearing strategy and memory budget independently of browser screenshots;
- keep panel revision separate from flash-chip revision;
- audit the complete package/installer/application/bootloader/staged-loader/recovery chain, not just application-level JEDEC checks;
- distinguish mock storage, host flash-model tests, package-static audit and physical power-cycle/recovery evidence.

The M55-specific source findings and candidate values remain only in the [M55 product audit](https://github.com/d5vnphr62h-lang/moog55/blob/docs/webplayer-firmware-transfer-audit-2026-12-28/docs/M55_FM1_PHYSICAL_PANEL_DISPLAY_AND_RECOVERY_AUDIT_2026-12-28.md). This cross-project addition does not imply product adoption or authorize implementation.


### 12. Long-duration BLE dependency diagnostics

A further reusable lesson is that transport CI should include traffic-volume and duration thresholds, not only connection and a small number of packets. Diagnostic counter formatters can overflow after counters grow, and the corrupted state may be in an unrelated caller register or variable. Verify the exact immutable dependency pin, enabled diagnostic defaults, bounded number *and separator* writes, and sustained target behavior. A fix on upstream main does not change a product's older pinned SHA. The M55 example is documented in its [product-specific physical panel and recovery audit](https://github.com/d5vnphr62h-lang/moog55/blob/docs/webplayer-firmware-transfer-audit-2026-12-28/docs/M55_FM1_PHYSICAL_PANEL_DISPLAY_AND_RECOVERY_AUDIT_2026-12-28.md).


### 12.1 Bounded diagnostic fix status — issue #131

The M55 audit recovered the full issue discussion: the fm1-base maintainer explicitly confirms applying the bounded `put_dec_n` + `put_c` patch to upstream `main`, covering both the BLE diagnostic line and the second calibration-log line. The patch bounds separator writes as well as number formatting. See the [contributor patch](https://github.com/yodalf/erik37/commit/6755d1f302f2cee6455ab0ff8c13c7e82e4afabd) and [maintainer confirmation in issue #131](https://githubhelp.com/charlesvestal/fm1-base/issues/131).

This is maintainer-confirmed upstream status, not proof of downstream adoption. The exact upstream fix SHA still needs to be captured by any product considering a dependency update; an older pinned commit remains unchanged and vulnerable to the reported issue.
