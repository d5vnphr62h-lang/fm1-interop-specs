# Central validation hub architecture

**Status: Design proposal — no downstream adoption or hardware conformance implied.**
**Parent baseline:** FM1-INTERSPECS PR #18, head `77bd48adaaafa49b9297bcdd23a53f3ace1da1a6`.

## 1. Purpose

FM1-INTERSPECS is proposed as the central catalogue, orchestration, evidence and traceability layer for reusable tests across FM-1 ecosystem projects. It does not absorb product implementation tests or become a shared runtime dependency.

The owner should be able to execute one ordered campaign, run every test that does not require the FM-1 first, and reserve physical device tests for the final stages. Each accepted result is recorded once and mapped to every project requirement it legitimately supports.

## 2. Repository boundaries

| Responsibility | Central Interspecs | Product repository |
|---|---|---|
| Generic USB-MIDI/BLE-MIDI protocol fixtures | Own | Consume/adapt, no automatic dependency |
| Generic MIDI event semantics and transport packet tests | Own | Add implementation-specific tests |
| Platform capability and host compatibility procedures | Own | Record exact app integration results |
| Device-independent mapping test method | Define method and evidence format | Own actual product mapping and expected behavior |
| Product DSP/engine/UI/parser tests | Index and cross-reference only | Own implementation and CI |
| Hardware test campaign templates | Own reusable procedure | Own product acceptance requirements |
| Hardware run evidence | Central evidence register, with project links | Retain implementation-specific logs |
| Firmware build/flash/rollback | Out of scope | Owner-approved project process |

No product repository is modified by this proposal. No project imports Interspecs as a runtime dependency.

## 3. Test layers

1. **L0 — Static/specification:** schemas, protocol rules, mapping tables, compatibility documentation and source review.
2. **L1 — Deterministic host fixtures:** pure encoding/decoding, byte vectors, parser edge cases, simulated clocks, state-machine tests.
3. **L2 — Project implementation CI:** product C/JS/WASM/firmware-adapter tests, parity, sanitizers, benchmarks and UI automation.
4. **L3 — Host/platform integration:** actual OS MIDI stack, browser APIs, native MIDI APIs, DAW port enumeration and application routing.
5. **L4 — Physical hardware:** named FM-1 hardware and firmware, cable/adapter, host, transport, direction and measured behavior.
6. **L5 — End-to-end project integration:** physical or fully representative combinations of FM-1, host, webplayer/DAW and project-specific behavior.

A pass at one layer does not imply a pass at a higher layer.

## 4. Test classification

Every test has one primary class and may have secondary tags:

- `PROTOCOL`: normative packet/frame semantics.
- `TRANSPORT`: USB-MIDI, BLE-MIDI, GATT, packetization and lifecycle.
- `PLATFORM`: OS/browser/native API capability.
- `MAPPING`: project-owned MIDI control or key/encoder mapping.
- `ROUTING`: ports, channels, direction, ownership, echo and reconnect.
- `DSP`: audio engine, signal processing and parity.
- `UI`: interaction, layout and accessibility.
- `STORAGE`: sample, patch, archive and data-format handling.
- `PERFORMANCE`: timing, latency, throughput, memory and CPU.
- `HARDWARE`: physical behavior or target-specific build constraints.
- `INTEGRATION`: multi-component or end-to-end behavior.

Required equipment is explicit: `NONE`, `HOST`, `FM1`, `FM1+HOST`, or `TARGET_TOOLCHAIN`. “Bluetooth” is not a single test: protocol simulation, OS pairing, BLE-MIDI GATT, OS MIDI-port exposure and physical FM-1 behavior are separate test levels.

## 5. Shared evidence and propagation rules

Evidence is recorded once with an immutable run ID and exact identity tuple. Project links point to that record; results are not copied as unqualified PASS labels.

A result may be propagated only when all relevant dimensions match:

- requirement and test ID;
- protocol/profile and direction;
- tested implementation or platform layer;
- device and firmware identity, when applicable;
- host OS, app/browser and versions;
- transport and adapter;
- test vector/procedure revision;
- exact source commit/build identity.

Propagation labels:

- **SHARED-PROTOCOL:** supports a generic protocol requirement only.
- **SHARED-PLATFORM:** supports a platform capability under the named OS/API version only.
- **PROJECT-IMPLEMENTATION:** supports one exact project implementation.
- **PROJECT-INTEGRATION:** supports one named component combination.
- **HARDWARE-COMBINATION:** supports only the named physical hardware/firmware/host tuple.
- **NOT-TRANSFERABLE:** similar-looking behavior does not establish the target project requirement.

A generic BLE-MIDI pass cannot establish FM1UNE's port-selection logic, Moog's FM1LINK profile decoder, or Roland's application routing. A shared transport result can reduce repeated transport checks, but project adapters still need their own tests.

## 6. Evidence states

Use these result values:

- `PASS`: procedure executed and every required assertion met.
- `FAIL`: executed and one or more assertions failed.
- `BLOCKED`: could not execute because a prerequisite was unavailable.
- `UNSUPPORTED`: target explicitly lacks the capability; include authoritative evidence.
- `NOT-RUN`: no execution evidence.
- `INCONCLUSIVE`: execution occurred but evidence is insufficient or ambiguous.
- `NOT-APPLICABLE`: requirement does not apply, with rationale.

Use these evidence classes: `SPEC-REVIEWED`, `PLATFORM-DOCUMENTED`, `HOST-CI`, `PROJECT-CI`, `HOST-INTEGRATION`, `PHYSICAL-TESTED`, `HARDWARE-BUILD`.

A workflow passing on an exact commit is CI evidence only. A fixture replay is not a production parser test. A pairing success is not a MIDI data-path test. A device-to-host pass is not a host-to-device pass.

## 7. Campaign execution order

### Campaign A — no FM-1 required

1. Protocol/schema/fixture checks.
2. USB-MIDI and BLE-MIDI packet encode/decode and malformed input tests.
3. GATT/ATT payload, timestamp and SysEx fragmentation boundary simulation.
4. Project mapping-table static checks and mapping simulator tests.
5. Project host CI, DSP parity, sanitizer and benchmark suites.
6. Platform/API capability review and browser/native distinction.
7. Host-only DAW and virtual MIDI loopback tests where a host is available.

### Campaign B — FM-1 required

8. Device enumeration and port identity.
9. USB-MIDI device→host and host→device independently.
10. BLE-MIDI GATT discovery, subscription and bidirectional MIDI independently.
11. Mapping capture: keys, buttons, encoders, master and channel behavior for the exact firmware profile.
12. Disconnect/reconnect, echo, note ownership and duplicate detection.
13. Webplayer/DAW end-to-end behavior.
14. Project-specific hardware tests, only where that project's features are involved.

Campaign B must never be marked complete from Campaign A evidence.

## 8. Required test record

The register uses two evidence tiers so that historical CI records are not backfilled with invented metadata.

### 8.1 Minimum machine-validated CI record

A CI record must include run ID, test ID, project, result, evidence class, exact source commit SHA, workflow name and run URL, execution environment, and explicit limitations. The catalogue version is recorded at register level. A null timestamp means the source record did not preserve a trustworthy observation timestamp; it must not be reconstructed from an approximate time.

### 8.2 Extended integration and physical campaign record

Before recording HOST-INTEGRATION, PHYSICAL-TESTED or HARDWARE-BUILD evidence as accepted project evidence, the schema's `campaign_details` object and semantic validator require catalogue/procedure revisions, operator, requirements, expected/observed results, artifact references and reviewer disposition. Extended evidence also requires an exact `observed_at` timestamp. The campaign record must additionally capture:
- catalogue revision and exact test-vector/procedure revision;
- date/time/timezone and operator;
- requirement(s) supported, expected result and observed result;
- device model/hardware revision/firmware build, or explicit N/A;
- host model, OS/build, app/DAW/browser version;
- transport, cable/adapter, port IDs, MIDI direction and channel;
- raw logs, traces and artifact references;
- deviations, limitations and reviewer/owner disposition.

For PHYSICAL-TESTED records, the validator additionally requires exact firmware identity, device/hardware identity, host/OS identity, cable/adapter, port IDs, direction and channel. HOST-INTEGRATION requires host/OS/app identity; HARDWARE-BUILD requires a TARGET-TOOLCHAIN environment. For mapping claims, the evidence record must link the exact mapping profile and firmware identity. A profile may be marked HARDWARE-VERIFIED only when a matching PASS PHYSICAL-TESTED record exists for that profile and exact firmware identity. Existing records that lack those fields remain limited to their recorded evidence class and must not be promoted by inference.

## 9. Governance and safety

- Interspecs may catalogue and link product tests; it must not silently rewrite product repositories.
- Project CI remains authoritative for the product implementation on its exact commit.
- No merge, firmware flash, license change, deployment or device reconfiguration is implied.
- Firmware versions and custom firmware profiles must remain distinct. Stock V16 behavior must not be inferred from FM1 Open V14 or RemoteFM1 custom firmware.
- Project-specific mapping and proprietary protocol semantics remain project-owned.
- Sample/library fixtures must respect source provenance and redistribution restrictions.

## 10. Implementation sequence

1. Complete inventory and assign provisional test IDs.
2. Review and approve the taxonomy and propagation rules.
3. Add a machine-readable catalogue and schema.
4. Add campaign manifests and evidence record schema.
5. Link existing CI workflows and project tests without changing their behavior.
6. Add a no-hardware preflight report that lists runnable, blocked and hardware-required tests.
7. Add hardware run sheets and populate only from actual user/device evidence.
8. Add project traceability reports.

This proposal does not claim that the central runner or automatic evidence propagation is implemented yet.


## 11. Firmware feature, control and display parity boundary

A product's WebPlayer and native firmware are separate implementations unless the repository proves that they share the same control and presentation layer. The central hub therefore distinguishes four independently evidenced edges:

1. **Implementation/build:** source is included in the target build and linked into the package.
2. **DSP behavior:** the relevant engine/module has deterministic host or target tests.
3. **Control exposure:** a physical encoder, button or inbound MIDI message has a documented route to the intended parameter/state, with exact mapping and value scaling.
4. **Operator feedback and hardware behavior:** the display shows the active page, parameter labels/values and unavailable states; physical controls and audible output are verified on the named hardware/firmware tuple.

Evidence at one edge must not be used to claim another. A module that compiles may have no user-accessible control route. A host test that changes a patch structure does not prove that the physical encoder reaches it. A full-size browser chassis does not prove the target TFT uses the same content or geometry.

The proposed \`CONTROL-001\` and \`UI-002\` catalogue methods index these boundaries without centralizing product UI/DSP code. Each project retains its own feature registry, MIDI/control map, screen renderer and acceptance tests. No common CC assignment is implied. Firmware pages may be compact, but every WebPlayer-visible capability must have a named firmware access route or an explicit state such as HOST REQUIRED, NOT IMPLEMENTED, HARDWARE NOT VERIFIED or DISABLED.

Target package build, static package audit, host simulator, browser layout automation and physical FM-1 testing remain separate evidence classes. No build or audit result authorizes flashing.
