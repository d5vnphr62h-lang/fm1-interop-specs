# FM-1 firmware build, control-surface and installation acceptance gates

**Status:** Proposed cross-project validation procedure — not a firmware requirement, not implemented, and not hardware-validated.  
**Originating observation:** Moog Modeler 55 physical FM-1 user test, 2026-12-27.  
**Scope:** Reusable engineering gates for FM-1 firmware projects. Project-specific controls, displays, DSP and update protocols remain owned by each product repository.

## 1. Why this procedure exists

A successful compile, a passing host test, a generated firmware package and a successful flash are different evidence classes. None alone proves that a user can operate the firmware on the physical FM-1.

The M55 Pocket test exposed a practical failure mode: the user could select edit pages with the SELECT push action, but turning the parameter encoders did not produce the expected usable/audible changes; parts of the display were not visible and the UI did not provide enough feedback to verify the selected parameter or value. The user accepts SELECT-push page selection; no control reassignment is requested by this observation.

This report is deliberately classified as **USER OBSERVATION / HARDWARE-PENDING**. It does not identify whether the underlying issue is input scanning, event dispatch, parameter binding, patch commit, DSP update, audio output, framebuffer geometry or physical display rendering.

## 2. Shared evidence ladder

Every project should report these as separate gates, pinned to the same candidate source identity where applicable:

| Gate | Evidence required | Does not prove |
|---|---|---|
| G0 — Source identity | Repository, branch, exact 40-character commit SHA, clean/dirty state and submodule/platform pins | Build reproducibility |
| G1 — Host validation | Host compile, unit/regression tests, sanitizers and deterministic simulator tests | Target ABI, target timing or physical controls |
| G2 — Target build | Target compiler/linker success, map/section/RAM checks, forbidden-helper and unresolved-symbol checks, package manifest | Flashability or working UI |
| G3 — Artifact identity | Package filename, size, SHA-256, build provenance and exact source SHA | That the user flashed this artifact |
| G4 — Install safety | Correct device/model/version preflight, backup/rollback route, power/cable checks, recovery path and explicit approval | Correct runtime behavior |
| G5 — Physical acceptance | Exact flashed package identity plus physical control, display, audio, MIDI and recovery tests | Behavior on other firmware versions or devices |

Do not collapse these into a single “firmware passed” status. A downstream result is transferable only to the exact code, firmware identity, test scope and environment it actually covers.

## 3. Physical control path acceptance

For each project-defined physical control, test and log the complete chain:

`physical control → raw input event → normalized event → mode/page dispatch → parameter ID → edit/patch state → DSP command/queue → sanitized active DSP value → observable output`

Minimum test cases:

1. Record each physical control independently: SELECT push, SELECT rotation, K1, K2, K3 and K4. Do not infer push and rotary behavior from one another.
2. On every supported edit page, record the active page, parameter ID, encoder delta, direction, acceleration, value before/after, range and step.
3. Record all mode/edit-enable preconditions before testing a control. If a control is intentionally gated (for example by an EDIT mode), verify the gate is enabled and visibly indicated; separately test that the locked state safely ignores input and does not apply stale encoder deltas after unlocking.
4. Verify that a control changes only its intended parameter and that page/mode transitions cannot leave stale encoder bindings.
5. Verify patch/state commit and DSP queue delivery. Compare requested/edit value with the sanitized value actually consumed by the render path.
6. For parameters expected to affect sound, run a repeatable audible-output test. A UI value changing without DSP effect is not a successful control path.
7. Test boundary values, rapid turns, direction reversal, page changes during movement, preset changes and mode transitions.
8. Record whether each result is host-simulated, target-build-only or physically observed.

The physical FM-1 mapping is project/firmware-specific. This procedure does not define universal K1–K4 assignments or MIDI CC numbers.

## 4. Display and feedback acceptance

For the physical 240×240 FM-1 display (or the actual display geometry of another target), verify:

- All essential pixels and UI regions are inside the active visible area; no clipping or off-screen content.
- Orientation, framebuffer dimensions, panel offsets, scaling and blit rectangle agree.
- Current mode, page/module, parameter labels, values and connection/error status remain readable.
- Every encoder's current assignment is visible while editing.
- Value feedback updates promptly and is consistent with the value committed to the DSP.
- No stale page/parameter labels remain after page or mode changes.
- Screenshots or framebuffer captures are paired with physical observations; a host screenshot alone is not proof of panel visibility.

A layout can be geometrically 240×240 in source and still fail on the physical panel due to offsets, clipping, rotation or panel-specific behavior.

## 5. Target build and package integrity

Before any installation candidate is declared ready:

- Build from a clean checkout at an exact commit SHA.
- Record toolchain identity/version, build command, target configuration, platform/submodule pins and all generated-source synchronization steps.
- Run host tests and target compilation separately; record both exact source identities.
- Inspect linker map, RAM/flash budgets, stack/workspace ownership, ISR-safe code/data placement and unresolved/forbidden runtime helpers.
- Confirm all required DSP modules, UI/control handlers, display code, transport adapters and recovery code are included in the target manifest.
- Generate the package once; record its size and SHA-256. Do not rely on a filename or “latest artifact”.
- Rebuild from the same source identity and compare reproducibility where the toolchain permits it.
- Ensure stale artifacts cannot be mistaken for the new package.

A target compile is not a firmware acceptance test. A package build is not proof that the package is safe to install.

## 6. Installation, recovery and flash gate

Installation is a separate, owner-controlled operation. Before flashing:

1. Identify the physical model and current firmware/bootloader version.
2. Verify that the package explicitly targets that model and supported update path.
3. Verify package SHA-256 against the reviewed build record.
4. Confirm a known backup or recovery method, including how to enter download/recovery mode if the UI or USB stack fails.
5. Confirm stable power and cable/host conditions; document any platform-specific restrictions.
6. Confirm that the update path preserves required calibration, identity, user data and boot/recovery regions.
7. Define expected progress, timeout, failure indication and post-install identity check.
8. Require explicit owner approval immediately before the flash action.

After installation, capture the device-reported firmware identity and compare it with the package/build record before testing controls. If identity cannot be established, the physical result is inconclusive.

Recovery and installer behavior must be verified against the exact firmware/bootloader identity on the device. Do not copy a recovery key combination, soft-key command, identity handshake or update protocol from another FM-1 firmware family. Where the active firmware cannot expose its own recovery UI, the project must document and test the independent bootloader/ROM recovery route before the candidate is considered flash-ready.

No automated workflow or central catalogue entry grants permission to flash. A failed or interrupted update must have a documented recovery procedure; never improvise flash-region writes during acceptance.

## 7. Cross-project application and boundaries

Apply the *gates and evidence vocabulary* to FM Tune/FM1UNE, Moog Modeler 55 and Roland S-760 × FM-1 where those projects build firmware for the FM-1. Keep the actual implementation contracts separate:

- Project-specific encoder/page/parameter maps remain in the product repository.
- DSP/audio acceptance is tied to that project's engine and expected sound.
- Display acceptance is tied to that project's UI and target framebuffer/panel behavior.
- MIDI/USB/BLE and SysEx semantics remain governed by their own project contracts and, where explicitly adopted, the relevant versioned Interspecs proposal.
- Firmware package, bootloader, update and recovery behavior must be reviewed against the exact platform/firmware baseline used by that project.

Do not copy M55 parameter mappings, UI assumptions, CC numbers, DSP semantics or flash layout assumptions into FM Tune or Roland. Transfer the validation method, not M55-specific behavior.

## 8. Proposed central catalogue additions

The following IDs are proposed test definitions only. They are not test results and must remain unexecuted until a project supplies its own exact firmware, host and hardware campaign details:

- `FWBUILD-001` — exact-SHA target build and artifact provenance.
- `FWFLASH-001` — install preflight, package identity and recovery readiness.
- `HWCONTROL-001` — physical control-to-parameter-to-DSP-to-audio path.
- `HWDISPLAY-001` — physical display bounds, readability and live parameter feedback.

These are shared procedures with project-specific test vectors and acceptance values. A central fixture pass cannot establish physical FM-1 behavior.

## 9. Source observation and status

M55 source observation: [M55 Pocket FM-1 hardware UX observation](https://github.com/d5vnphr62h-lang/moog55/blob/audit/m55-ble-central-test/docs/M55_POCKET_FM1_HARDWARE_UX_OBSERVATION_2026-12-27.md).

The M55 report records that SELECT-push page selection is accepted, K1–K4 parameter response was not usable/audible in the user's test, and part of the display was not visible. The exact firmware identity and physical trace from encoder event through DSP/audio remain to be captured. No root cause is asserted.

**Governance:** Documentation/test-design only. No product firmware, source implementation, licenses, update packages or device state are changed by this procedure. No merge or flash is authorized.