# FM1UNE parameter and MIDI CC registry — source review

**Reviewed FM1UNE main:** `5234384030888fe8ec7c127a6da5972d382341a0`  
**Candidate registry PR:** https://github.com/d5vnphr62h-lang/fm1une/pull/78  
**Candidate head at review:** `ee0d1620071d2a386b037b17da2690dccecb0090`  
**Status:** source-derived candidate; not owner-approved or frozen.

## Findings

The previous `docs/MIDI_PROTOCOL.md` table was stale against the current WebPlayer source. Current `web-player/app.js` maps:
- CC 20–25: root, scale, retune, flex, humanize, vibrato;
- CC 27–29: input gain, output level, bypass;
- CC 30–33: EQ high-pass, low-mid, presence, air;
- CC 34–37: sequencer BPM, swing, length, loop.

Therefore CC 30 is not preset selection in current source. CC 27/28 are active input/output gain controls, and CC 29 supports inbound and outbound bypass. CC 26 is not in the app map.

Other important boundaries:
- Scale index 3 (Minor Pentatonic) is defined locally, but MIDI CC 21 is restricted to 0–2. UI paths currently disagree about whether index 3 can be selected.
- Humanize and vibrato are stored/transmitted but have no active audible Worklet DSP use.
- Shared C dynamics, EQ, pitch and sequence primitives do not prove firmware UI/MIDI binding or target parity.
- Output level, flex policy, feedback and character algorithms remain WebPlayer-owned.
- Browser user presets use localStorage; FM-1 internal-memory persistence is not established.

## Candidate registry and validation

PR #78 adds:
- `schemas/fm1une-parameter-registry-candidate-2027-01-02.json`, with raw ranges, defaults, conversions, ownership, firmware boundary and persistence notes;
- a corrected `docs/MIDI_PROTOCOL.md`;
- `web-player/tests/parameter-registry.test.mjs`, checking that registry MIDI CC assignments match the actual app `CC` object and that parameter/state domains remain distinct;
- workflow steps in the two WebPlayer CI workflows.

On exact PR #78 head, the parameter-registry test step passed in FM1U WebPlayer CI run [53230214573](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53230214573). The separate WebPlayer checks and C/C++ CodeQL jobs were still running at this source-review update. This is exact-head PROJECT-CI evidence only; no physical mapping claim is made. The candidate is not an owner-approved firmware registry and assigns no physical FM-1 control IDs.

See FM1UNE PR #78 and its source audit document:
`docs/architecture/WEBPLAYER_PARAMETER_REGISTRY_SOURCE_AUDIT_2027-01-02.md`.


## Interspecs validation

The updated central catalogue, source-review and evidence-register branch passed its exact-head validation: PR #19 head `73cde2340d7489f120fd5db4f4f7e6047f99b4c6`, workflow run [53230392199](https://github.com/d5vnphr62h-lang/fm1-interop-specs/actions/runs/53230392199). This validates Interspecs schemas/catalogue consistency only; it is not FM1UNE product or hardware evidence.
