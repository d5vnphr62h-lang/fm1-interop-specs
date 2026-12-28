# Cross-project physical interface, display and update-chain contracts

**Date:** 2026-12-28  
**Status:** Cross-project DESIGN GUIDANCE / proposal only. Not a product specification, implementation mandate, owner approval or target certification.  
**Scope:** Reusable principles for FM1UNE, Moog Modeler 55 and Roland S-760 × FM-1. Product-specific hardware mappings and implementation conclusions remain in their owning repositories.

## 1. Physical interface parity is measurable, not visual

A WebPlayer can depict more controls than the target device physically provides. A firmware candidate must therefore maintain an explicit inventory and disposition for every physical input:

- keys and their press/release/velocity semantics;
- buttons and edge/hold/repeat behavior;
- encoders, including direction, detent interpretation and relative-delta semantics;
- potentiometers and ADC resolution/range;
- LEDs and display feedback;
- controls that are reserved, mode-specific or intentionally inactive.

For each control, record its mapping in every relevant UI mode, the parameter/action changed, bounds and wrap behavior, event ownership, MIDI feedback (if any), and the tests that prove it. Do not equate a visible label, HTML mock control or MIDI CC declaration with an active firmware mapping.

Rotary encoders commonly provide relative deltas rather than absolute positions. A mode transition cannot assume the firmware can recover a knob's physical position. The input API may also consume accumulated deltas when polled; define one owner/reader per encoder and decide what happens to detents while a control is inactive. A reserved encoder should be deliberately drained or explicitly documented as inactive, not left ambiguous.

A physical encoder may have no push switch. Do not infer a press action from a WebPlayer knob's click/tap affordance. Distinguish a separate panel button (for example a SELECT/SEL key) from a SELECT rotary encoder.

## 2. Display parity is a hardware contract

A screen preview is not a display-driver validation. Pin and test at least:

- native width/height, orientation and coordinate origin;
- controller family/revision and initialization sequence;
- RGB/BGR order, pixel format, byte order and offsets;
- SPI bus, clock and power/backlight sequencing;
- DMA buffer location, alignment, ownership and lifetime;
- tearing/TE availability and refresh strategy;
- framebuffer or strip-buffer allocation, pool/RAM budget and worst-case redraw time;
- clipping, long text, full-screen and mode-specific layouts.

Panel revisions can differ independently of flash-chip revisions. Keep those as separate hardware identity dimensions. A candidate that accepts two JEDEC IDs has not thereby proven correct display initialization on two panel variants.

If a full-screen framebuffer consumes significant pool memory, include its exact byte cost and remaining headroom in the same report as DSP workspaces, effects and DMA buffers. A host screenshot or clipping assertion proves only the host renderer's behavior. A target link proves the image fits the linker model; neither proves physical colours, tearing, refresh timing or DMA safety.

## 3. Update and recovery are an end-to-end chain

Treat firmware installation as a sequence of separately testable components:

1. package format, model identity and checksum validation;
2. host installer and transport handshake;
3. running application update service and staging logic;
4. bootloader update-record recognition and loader handoff;
5. RAM-resident update loader and flash erase/program/read-back;
6. restart, boot validation and post-install identity check;
7. recovery path that still works if the application or ordinary installer no longer starts.

A package parser or static compatibility audit can prove that a package declares a valid model, region map, chip key, image checksum, supported flash IDs or recovery boundary. It does not prove that the target accepted the package, that a physical flash was written correctly, that the device rebooted, or that recovery was successful.

Map every component that can read, erase, program or identify flash. Runtime storage, bootloader, update loader, rescue utility, installer and package generator must agree on supported device IDs, capacity, address spaces and reserved regions. A compatibility flag in the application alone is insufficient if an updater or rescue loader rejects the same part.

Unknown or unsupported storage identities should fail closed before destructive operations. Preserve device-specific calibration, pairing and user data. Do not infer that an address range is unused merely because the current firmware's map does not allocate it; other firmware versions may have stored data there.

## 4. Persistence and interruption evidence

Separate these evidence layers:

- application record validation and schema-migration unit tests;
- storage API tests with a mock backend;
- host NOR-flash model tests, including A/B commits, CRC and power-cut simulation;
- exact target compile/link and package audit;
- hardware write/read-back and complete power-cycle verification;
- physical interruption/recovery tests, with adjacent-region preservation.

A mock-store harness is not a flash test. A host NOR model is not a physical power-cut test. A “SAVED” status or successful package transfer is not proof of persistence after full power-off. For every physical write, record the exact device, flash ID, backup identity/hash, operation, read-back comparison and rollback path.

## 5. Evidence ladder and candidate identity

Record the exact repository, branch, commit SHA, toolchain/BSP pins, build configuration and artifact hash for each result. Keep these labels separate:

- SOURCE-CONFIRMED;
- HOST-CI-PROVEN;
- TARGET-BUILD / LINK-PROVEN;
- PACKAGE-STATIC-AUDIT-PROVEN;
- EMULATOR-MODEL-PROVEN;
- HARDWARE-VALIDATED;
- HARDWARE-PENDING;
- UNRESOLVED.

Do not promote package checks, screenshots, target link success or host storage tests into physical-device claims. Test each bootloader and hardware variant that is part of the product compatibility target.

## 6. M55 case reference (product-specific facts stay in Moog55)

The [M55 FM-1 physical panel, display and update/recovery audit](https://github.com/d5vnphr62h-lang/moog55/blob/docs/webplayer-firmware-transfer-audit-2026-12-28/docs/M55_FM1_PHYSICAL_PANEL_DISPLAY_AND_RECOVERY_AUDIT_2026-12-28.md) records a concrete example:

- exact PR #160 host validation, target package and FM1Kit static audit pass on one named commit;
- a full 240×240 canvas adds 46,080 bytes over the prior 240×144 canvas;
- two rotary roles are used only in sequencer/arp/960 modes in the inspected application path;
- static package audit recognizes both known flash IDs and the recovery boundary, but neither flash variant nor the physical display has been validated on hardware.

Those M55-specific values, IDs, control names and addresses are intentionally not generic requirements for other products.

## 7. Governance

This document records reusable engineering guidance only. It does not change any product specification, code, tests, branch, PR, firmware, deployment, license or hardware. Product adoption requires a separate proposal in the owning repository and explicit owner approval.


## 8. Long-duration dependency diagnostics and traffic stress

A transport's short connect/send/receive smoke test does not clear all dependency code paths. Diagnostic loggers often format counters whose lengths grow with uptime or packet volume. A fixed-size buffer can be safe at startup and overflow only after sustained traffic; the symptom may appear in an unrelated caller variable if the overflow corrupts saved registers or stack state.

For any selected USB/BLE stack dependency:

- record the exact immutable dependency SHA, not only its repository name or current upstream branch;
- inspect the exact pinned source for enabled diagnostics, counter formatting, packet logging and stack usage;
- determine whether diagnostic paths are enabled by default under the selected configuration;
- bound both numeric formatting and separator/character writes, not just the number conversion;
- add maximum-value formatting tests and long-duration packet-volume tests;
- verify the fix is present in the exact pinned commit; an upstream-main fix does not repair an older pinned SHA;
- exercise the actual target with sustained traffic while monitoring unrelated control state, audio, reconnect and crash behavior.

The M55 audit records a concrete report against its exact fm1-base pin: [M55 physical panel, display and update/recovery audit](https://github.com/d5vnphr62h-lang/moog55/blob/docs/webplayer-firmware-transfer-audit-2026-12-28/docs/M55_FM1_PHYSICAL_PANEL_DISPLAY_AND_RECOVERY_AUDIT_2026-12-28.md). The finding remains a dependency risk pending exact fixed-commit comparison and M55 hardware validation; it does not authorize changing the dependency.


## 8.1 Bounded diagnostics — corrected evidence status

The M55 follow-up audit now has the complete discussion for fm1-base issue #131. The maintainer explicitly confirms that the bounded patch was applied to upstream `main`. The patch uses a bounded decimal formatter and a bounded character writer, because bounding number formatting alone does not stop individual separator writes from overrunning. It covers both the BLE link diagnostic line and the second calibration-log line.

The contributor's patch and reported tests are visible at [commit 6755d1f](https://github.com/yodalf/erik37/commit/6755d1f302f2cee6455ab0ff8c13c7e82e4afabd); maintainer confirmation is recorded in [issue #131](https://githubhelp.com/charlesvestal/fm1-base/issues/131). This is **MAINTAINER-CONFIRMED UPSTREAM FIX**, not proof that any downstream product uses it. A product pinned to the older SHA remains on the pre-fix source until its dependency is deliberately updated and revalidated.

For M55, the exact upstream fix SHA is still not recovered; the pinned M55 dependency remains `aa9042691c1a51c9c0360a708e9f94196cbd4e8b`. See the [M55 product audit](https://github.com/d5vnphr62h-lang/moog55/blob/docs/webplayer-firmware-transfer-audit-2026-12-28/docs/M55_FM1_PHYSICAL_PANEL_DISPLAY_AND_RECOVERY_AUDIT_2026-12-28.md).


## 8.2 Diagnostic feature defaults are part of dependency risk

When a dependency bug is gated by a diagnostic or optional feature, audit both the implementation and the product's exact configuration. Do not mark the path irrelevant merely because it is optional upstream. Check whether the option is explicitly disabled, enabled, or inherited from a default, and verify that default against the exact dependency version.

For the M55 example, the candidate selects `ble_stack = "own"` and does not set `ble_diag = false`; fm1-base documents diagnostics as retained by default. The issue #131 path is therefore configuration-relevant for that candidate. A temporary disablement may remove observability and needs explicit product-owner approval; it is not equivalent to adopting the upstream fix.
