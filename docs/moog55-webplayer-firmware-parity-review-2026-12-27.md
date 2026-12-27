# Moog Modeler 55 — WebPlayer/firmware parity post-mortem and cross-project lessons

**Review date:** 2026-12-27  
**Source candidate:** [moog55 PR #150](https://github.com/d5vnphr62h-lang/moog55/pull/150), branch \`claude/m55-fw-candidate-2026-12-27\`, exact HEAD \`373528928e3bdb6e2ca0eb0918e711fe61a0dc7f\`.  
**Status:** source audit and transfer guidance; no Moog, FM Tune or Roland implementation changed by this review.

## 1. Executive finding

The Moog WebPlayer and the native FM-1 firmware are **two separate user-interface and control implementations over a related synthesis engine**, not one UI that is automatically carried into firmware.

The source candidate contains substantial native DSP and firmware work. Its target configuration compiles the M55 C engine and modules, and the build synchronizes canonical files from \`engine-c/\` into the pinned \`fm1-base\` application. However, that does not make the firmware control surface, parameter map, display or real-device behavior equivalent to the WebPlayer.

The user's reported result — WebPlayer parameters audibly respond to knob movement, while the flashed firmware appears to show a smaller/less complete screen and its controls do not produce the expected sound changes — is consistent with several source-level gaps below. It cannot be conclusively attributed to one exact binary until the firmware actually flashed is identified by its package hash/build identity.

## 2. What the source proves

### 2.1 WebPlayer control path

In the candidate's WebPlayer:

- \`web/index.html\` defines a 1200×675 FM-1 chassis, a central 240×240 TFT canvas, left/right encoder banks, function buttons and the 27-key keybed.
- \`web/ui.js\` resolves the four context-sensitive knob assignments from the current page. \`turnK()\` updates the selected parameter in the WebPlayer state and calls \`commit()\`, which sends the patch/effect state into the audio engine.
- \`web/fm1link.js\` supports MIDI Learn for arbitrary incoming CCs and a separate RemoteFM1 profile for the custom M55 panel messages. RemoteFM1 encoder messages CC16–22 are interpreted only under that profile and the accepted channel rules.
- Consequently, an external MIDI controller's knobs are not automatically universal synth controls: the CC must match a learned assignment or the selected RemoteFM1 mapping. A connected input port alone does not establish a parameter binding.

### 2.2 Native firmware control path

In \`firmware/app/app.c\`:

- \`app_input_only()\` handles physical keys, buttons and encoder deltas.
- The K1–K4 edit encoders are read into \`edit_parameter()\` only while EDIT is enabled and the app is not in sequencer or arpeggiator mode. When EDIT is disabled, the encoder deltas are deliberately drained.
- SEL and the ENV/LFO/GLO/FX buttons select a limited set of native edit pages. The firmware editor is a separate C implementation, not the WebPlayer's dynamic page/knob registry.
- \`draw()\` starts a 240×240 canvas and blits it to the TFT. It displays the preset, status, page, EDIT state, four parameter labels/values and basic USB/BLE/CPU/XRUN status. Sequencer and arpeggiator modes have their own screens.
- This uses the declared 240×240 framebuffer, but it does **not** reproduce the WebPlayer's complete 1200×675 chassis, control context, graph panels or feature-discovery UI. The source does not prove a 70–75% physical pixel-scaling defect; it proves a much smaller native screen-information model. Actual physical scaling still needs a device capture.

### 2.3 Native MIDI control contract

The firmware candidate implements a fixed, project-specific control map:

- Outbound panel encoders use relative CC16–22 on the reserved panel channel; panel buttons use their own reserved note messages.
- Outbound MASTER is a paired CC7/CC39 value.
- Inbound parameter control is accepted only on MIDI channel 16, and only for CC40–54.
- Channel 15 is ignored by the inbound synth path; channel 16 is CC-only. Unknown CCs and unrelated channels are ignored.
- The inbound path has no generic arbitrary-CC MIDI Learn equivalent to the WebPlayer. It also does not assemble the inbound 14-bit MASTER pair in this candidate.

Therefore a generic MIDI player/controller sending its usual CCs on channel 1 (or another channel) will not drive these firmware parameters unless it is explicitly configured to send the candidate's channel-16 CC40–54 contract. The WebPlayer's MIDI Learn and the firmware's fixed CC map are not interchangeable.

### 2.4 DSP modules and integration

The target manifest lists \`m55_dsp.c\`, modules 902, 984, 911, 904A and 921, and the patch data. \`firmware/sync_engine.py\` stages the canonical engine/module source into the pinned fm1-base build tree. Host logs report the 911 contour, 904A ladder and 921 oscillator regression suites passing.

That is meaningful source/build/test evidence. It does not prove that every module is reachable through the firmware UI, that every WebPlayer parameter has a firmware equivalent, or that each module behaves correctly on a physical FM-1. “Compiled into the package”, “DSP unit-tested”, “exposed by a control route”, and “audibly verified on hardware” are four different claims.

## 3. Exact CI and package evidence — and its limits

| Evidence | Exact identity | Result | What it establishes |
|---|---|---|---|
| Host validation [#1003](https://github.com/d5vnphr62h-lang/moog55/actions/runs/52026453905) | Candidate \`373528928e3bdb6e2ca0eb0918e711fe61a0dc7f\` | PASS | Host simulator, canonical C DSP tests, panic ownership, CC handoff, benchmark and scripted firmware acceptance passed. |
| Target package [#212](https://github.com/d5vnphr62h-lang/moog55/actions/runs/52026448833) | Same candidate SHA | Target job PASS; FM1Kit audit job CANCELLED | A \`m55pocket.fwsc\` package was built. The package SHA-256 is \`a9fad1149838d81b1d14a9e0f40fc93690bd1685371899603f11ad0e60ebb5d9\`. |
| Separate FM1Kit audit [#214](https://github.com/d5vnphr62h-lang/moog55/actions/runs/52032461281) | Runner-fix branch \`bd52f6f64c5604485295b7f980fc5f5052cb32bd\`; same package SHA-256 | PASS | Static package identity, chip/checksum, flash-sector safety and recovery-path audit passed for the byte-identical package. The audit run was not executed from PR #150's source branch. |

The candidate remains Draft/HOLD. The owner has confirmed that package SHA-256 `a9fad1149838d81b1d14a9e0f40fc93690bd1685371899603f11ad0e60ebb5d9` is the package installed on the FM-1 for the newly reported observations. The package build and static audit do not test physical screen rendering, encoder behavior, audio output, MIDI round-trip, target CPU timing or actual module sound on an FM-1. The host simulator cannot establish those physical outcomes. The release metadata was also recorded as incomplete in the candidate evidence register.

## 4. Root-cause candidates for the reported control failure

These are source-supported hypotheses, not a claim that the user's flashed unit has been diagnosed:

1. **EDIT gate:** K1–K4 are intentionally inactive for patch editing until EDIT is enabled. If the operator expects continuous direct control, the current firmware interaction model differs from the WebPlayer.
2. **Page/parameter discoverability:** the native firmware has a fixed page switch and parameter-label table. It does not inherit the WebPlayer's context-sensitive knob assignment model.
3. **MIDI contract mismatch:** generic controller CCs are ignored unless they match channel 16 / CC40–54. The WebPlayer's Learn feature can bind other CCs; the firmware cannot in this candidate.
4. **Direction confusion:** the panel's outbound CC16–22 map is not the same as the inbound synth parameter map. Seeing outbound encoder messages does not prove that incoming controller knobs can control the synth.
5. **DSP exposure gap:** a module may be compiled and unit-tested while its controls, patch representation or routing are absent/incomplete in the firmware app.
6. **Binary identity:** this uncertainty is now resolved for the newly reported observation: the owner identifies the installed package as SHA-256 `a9fad1149838d81b1d14a9e0f40fc93690bd1685371899603f11ad0e60ebb5d9`, the package produced by the PR #150 candidate build. This ties the report to that package identity; it does not upgrade the build/static-audit evidence into physical acceptance.

## 5. Transfer to FM Tune and Roland S-760

| Lesson | FM Tune / FM1UNE | Roland S-760 × FM-1 |
|---|---|---|
| WebPlayer is the functional reference, but firmware needs an explicit feature-to-control route | Already stated in Draft [PR #24](https://github.com/d5vnphr62h-lang/fm1une/pull/24): every WebPlayer-visible feature must have a named firmware route or visible HOST REQUIRED / NOT IMPLEMENTED / HARDWARE NOT VERIFIED state. Retain its feature registry and F0–F8 gates. | Add the same rule to the firmware/control-surface acceptance matrix; do not assume the sampler object graph or DSP is complete because its modules compile. |
| Full physical panel geometry and screen fit are separate from the 240×240 TFT content | Keep the 240×240 screen compact but functionally discoverable; each page must show the four active knob labels and values. | Draft [PR #29](https://github.com/d5vnphr62h-lang/rs760-for-fm1/pull/29) already adopts the 1200×675 chassis, central 240×240 TFT, full control geometry and rotate/scale viewport approach. Its host geometry tests do not replace physical iPhone/Android display checks. |
| MIDI Learn and fixed firmware maps must have explicit contracts | Keep FM Tune's own channel-1 protocol and its own learned CC profiles. Draft [PR #23](https://github.com/d5vnphr62h-lang/fm1une/pull/23) explicitly excludes M55 CC40–54/channel-16 assignments. Do not copy M55's map. | Keep Roland's mapping profile separate and evidence-based. Do not import Moog's encoder or parameter CC assignments into S-760. |
| Parameter state must have one authoritative path to DSP and visible feedback | Keep the shared C/WASM/firmware parameter model; test WebPlayer → normalized event → state → DSP and display feedback. | Test physical/virtual encoder or MIDI event → S-760 object/parameter state → voice/sample behavior → display feedback. |
| Host CI, target build and physical acceptance are distinct gates | FM Tune's existing F0–F8 sequence already separates source/host, target, platform, physical and release checks. Keep that separation. | Keep Roland host C99, PI32v2 compile/link, browser geometry, physical MIDI and physical audio as separate evidence classes. |

### Explicit non-transferable items

- Do not copy M55 DSP modules, Moog patch graph, oscillator/filter semantics, preset-bank layout or firmware package assumptions into either product.
- Do not copy M55 channel-15 panel messages or channel-16 CC40–54 parameter map into FM Tune or Roland.
- Do not treat a shared USB/BLE fixture, a successful host test or a target compile as proof of the product's physical UI, MIDI control or audio behavior.
- Do not promote a proposed mapping to verified without raw device traces and exact firmware identity.

## 6. Proposed central test additions

The central catalogue adds two **PROPOSED** test methods, not new implementation tests:

- \`CONTROL-001\`: project-specific physical encoder/external MIDI CC → named parameter → DSP state/output → visible feedback, including exact channel/CC/value scaling and no unintended echo.
- \`UI-002\`: project-specific full-screen geometry and feature discoverability, including 1200×675 chassis fit, 240×240 TFT content, four active parameter labels/values, and explicit unavailable states.

Each project owns its own implementation tests and expected mapping. The central repository only indexes the methods and evidence boundary. No common CC assignment or shared UI runtime is introduced.

## 7. Governance

Moog PR #150 remains Draft/HOLD. FM Tune PR #23/#24 and Roland PR #29 remain independent Draft workstreams. This review changes only the central Interspecs documentation/catalogue. It does not alter product code, merge any PR, flash firmware, change licences or claim physical validation.


## 8. Owner follow-up — physical feature visibility without control (2026-12-27)

The owner reports that the installed firmware exposes and visibly displays multiple function pages, so the functions are not simply absent from the screen. However, the physical rotary encoders do not change the selected parameters as expected from the WebPlayer, and the functions do not produce the expected audible parameter changes. The owner identifies the installed package as SHA-256 `a9fad1149838d81b1d14a9e0f40fc93690bd1685371899603f11ad0e60ebb5d9`.

This narrows the next investigation from general feature discovery to the full control chain:

1. page/context selection and the active four-parameter assignment;
2. EDIT gate and encoder-delta consumption;
3. parameter target resolution and mutation;
4. DSP/runtime handoff;
5. display feedback and audible output.

The report is owner-provided physical observation, not an instrumented MIDI trace or repeatable acceptance run. Keep its result as **reported FAIL / evidence incomplete** until the specific page, EDIT state, encoder, before/after values and output observation are captured in a structured run. Do not infer that every page or module fails identically.
