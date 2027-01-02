# Moog FM1LINK adapter contract — source review

**Evidence class:** PROJECT-SOURCE / SOURCE-REVIEWED  
**Reviewed repository:** `d5vnphr62h-lang/moog55`, default branch `main`. **Exact source snapshot:** `1d26a9df839d86fc3f7d576098d504b62ca99c76`.
**Review scope:** Moog Modeler 55 host-side FM1LINK adapter source and its three focused Node.js test files.  
**Physical hardware status:** NOT VERIFIED.

## Reviewed implementation

The reviewed source is `web/fm1link.js`. Focused tests are:

- `tests/fm1link.test.js`
- `tests/fm1link.integration.test.js`
- `tests/fm1link.autoselect.test.js`

The Moog CI workflow `.github/workflows/ci.yml` runs `sh tests/run_all.sh`; that runner includes the FM1LINK test files. The central inventory records the project-local suite and workflow. This document is a source review, not a fresh execution of Moog CI.

## Source-backed host adapter contracts

| Contract | Implementation behavior covered by tests | Evidence boundary |
|---|---|---|
| First-use input selection | Selects one unambiguous FM-1 input; if there are multiple candidate FM-1 inputs, it does not guess. A sole connected input may be selected. | Simulated Web MIDI ports |
| Explicit input choice | A deliberate empty/none selection is retained; later discovery does not silently replace it. | Simulated Web MIDI ports |
| Input lifecycle | Selected input detaches on disconnect and can rebind under the same port ID on reconnect. No automatic failover to a second input. | Simulated state-change callbacks |
| Output routing | Default send targets the explicitly selected output. FM-1-only sends reject unrelated outputs. Broadcast requires an explicit all-target argument. | Stub output ports |
| Note route ownership | Captured output ID can be used for paired Note On/Note Off even if the current selection changes. | Unit-level stub outputs |
| Message decoding | Stock is the default profile; channel 15/16 messages are not interpreted as RemoteFM1 controls in stock mode. | Decoder unit tests |
| RemoteFM1 profile | Optional decoder tests cover a 27-note range, button IDs, encoder modes and master CC pair. | RemoteFM1-derived proposal only; explicitly unverified on hardware |
| MIDI learn | Learned CC/note bindings are validated, replace prior bindings by target/source, and take precedence over the optional built-in RemoteFM1 map. | Host adapter unit tests |
| Platform capability | Runtime Web MIDI API, secure context and Permissions Policy are checked separately; iOS without Web MIDI is reported as unavailable. | Stubbed navigator/platform tests; not a browser certification matrix |
| Output reconnect | Selected output disconnect/reconnect is surfaced through callbacks. | Simulated state-change callbacks |

## Mapping-profile decision

The `moog55.fm1link.adapter` profile remains **SOURCE-REVIEWED**, with an empty `mappings` array. This is intentional.

The tests contain RemoteFM1-derived message conventions, but the source explicitly states that those conventions are not verified on hardware and that stock FM-1 V16 panel events must be learned from observed MIDI. The test suite also validates generic MIDI learn and host routing, not a captured stock firmware map. Therefore this review does not promote any CC, note, channel or button mapping to a hardware-verified profile.

## Non-claims

This review does not establish:

- physical USB-MIDI or BLE-MIDI connectivity, GATT behavior, MTU negotiation or transport reliability;
- actual port enumeration or message delivery by a physical FM-1;
- stock FM-1 V16, FM1 Open V14 or RemoteFM1 hardware mapping;
- iOS Safari Web MIDI support;
- end-to-end M55 control behavior on a connected FM-1.

Physical capture remains governed by `docs/host-validation-run-sheet.md` and must identify the exact device, firmware, host and transport.

## Reproduction in the Moog repository

The authoritative project CI command is:

```sh
sh tests/run_all.sh
```

This command belongs to the Moog repository. Interspecs does not execute or modify the downstream project.
