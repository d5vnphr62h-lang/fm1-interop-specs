# Central adapter lifecycle traceability

**Status: source review against exact inspected project snapshots.** This document maps the synthetic central contract in `ADAPTER-001` to existing project behavior and tests. It does not claim a fresh downstream CI run.

| Project | Reviewed branch | Exact source commit |
|---|---|---|
| FM1UNE | `main` | `5234384030888fe8ec7c127a6da5972d382341a0` |
| Moog Modeler 55 | `main` | `1d26a9df839d86fc3f7d576098d504b62ca99c76` |
| Roland S-760 × FM-1 | `main` | `04d502291ac5858332b512bccf198064a9c63f97` |

## Summary matrix

| Central contract | FM1UNE WebPlayer | Moog FM1LINK | Roland S-760 × FM-1 |
|---|---|---|---|
| Sole/ambiguous candidate selection | **Not covered.** The app binds every input and chooses the first output. | **Covered.** Default selection chooses one unambiguous FM-1 input, or the sole connected input; ambiguity is left unselected. | **Not applicable at app layer.** The reviewed app uses platform `midi_send`; it does not enumerate Web MIDI ports. |
| Explicit no-port selection | **Not covered.** No port chooser or persisted explicit-none state. | **Covered.** Explicit empty input selection is retained; later discovery does not auto-select. | **Not applicable at app layer.** |
| Note On/Off owner capture | **Partial.** Incoming note ownership is keyed by channel/note for the target state. UI-generated outgoing notes use the fixed channel and the current `midiOutput` at each send; no captured output-port ID is stored. | **API support and unit-level coverage.** `noteOn`/`noteOff` accept a captured output ID; tests verify pairing to that ID after current selection changes. Caller-level lifecycle ownership is not established by this primitive test alone. | **Covered for note/channel.** The app stores `key_note[]` and `key_channel[]` at Note On and releases using those captured values when route settings change. No host-port identity exists in this app layer. |
| Disconnect / same-ID reconnect | **Not covered.** `onstatechange` refreshes all inputs and chooses the first output again; no stable selected-port identity contract or lifecycle test. | **Covered.** Selected input detaches without failover and rebinds under the same ID; selected output disconnect/reconnect is surfaced by callbacks. | **Not applicable at app layer / not covered here.** Platform USB/TRS queue handling is separately tested; no app-level port lifecycle state machine. |
| No silent failover | **Not guaranteed by source.** The first output is selected on every refresh. | **Covered.** Tests explicitly verify no input failover after disconnect. | **Not applicable at app layer.** |

## FM1UNE — source and gap

Current-main sources (snapshot `5234384030888fe8ec7c127a6da5972d382341a0`):
- `web-player/app.js`
- `docs/MIDI_PROTOCOL.md`
- `.github/workflows/ci.yml` and `.github/workflows/fm1u-ci.yml`

Observed behavior:
- `connectMidi()` requests Web MIDI with `sysex:false`.
- `refreshMidi()` attaches the same handler to every enumerated input and selects `outputs[0]`.
- `onMidiMessage()` accepts only channel 1 (zero-based channel index 0); Note On and Note Off update the held-note target state.
- UI-originated notes send on the current `midiOutput` and fixed channel. The held-note record stores note/source, not output port ID or channel.
- `statechange` invokes a full refresh. This detaches and reattaches input handlers, then chooses the first currently enumerated output.

Consequences for central coverage:
- The implementation does not satisfy the central no-guess port-selection contract as written: all inputs are bound and the first output is selected.
- A port reorder or output disconnect/reconnect could change which first output is selected. There is no selected-output ID persistence or explicit no-port state.
- No dedicated Web MIDI adapter unit/integration suite or native CoreMIDI host is integrated on current main. Existing DSP/runtime tests do not establish this adapter behavior. New adapter tests exist on Draft PR #68 and #70 and are catalogued separately; they must not be counted as main-branch coverage.

These are source-level gaps against the proposed central contract, not claims that the current app is malfunctioning. Any downstream change requires a separate product-repository task and approval.

## FM1UNE — Draft candidate evidence (not integrated)

Two exact-head candidate snapshots were inspected separately from main:

| Candidate | Exact head | Scope | Exact-head CI | Boundary |
|---|---|---|---|---|
| PR #68 | `25d2faf9fe559e96bfd7b63603d2392dc46b7227` | Native iOS CoreMIDI host, JS bridge, source-aware WebPlayer router and tests | WebPlayer CI, WebPlayer checks, Native iOS Host, CodeQL and isolated target probe all PASS | Host/Simulator tests only; no physical iPhone/FM-1 acceptance |
| PR #70 | `780173316404025a96f24963f154a22ee6f7030d` | Contains all #68 files and adds portable C MIDI router, runtime ownership and pitch profiles | WebPlayer CI, WebPlayer checks, Native iOS Host, CodeQL and isolated target probe all PASS | Draft stacked candidate; not current main or physical firmware |

PR #70 contains the full #68 file set (25 files) plus firmware/DSP/test/build changes. Treat it as a consolidated candidate; do not merge #68 followed by unchanged #70.

### PR #70 firmware source-review gaps

- C firmware ownership is keyed by USB/BLE/LOCAL source class + channel + note, while the JavaScript router keys by concrete input port ID + channel + note. Multiple same-transport endpoints cannot be isolated by the C ownership table as currently defined.
- `fm1_midi_router_release_source_channel()` clears router ownership but does not itself enqueue a runtime release event. The disconnect adapter must deliver a matching `FM1_MIDI_EVENT_ALL_NOTES_OFF` to `fm1_fw_runtime_apply_midi_event()`.
- Queue overflow clears router ownership and enqueues a global panic; runtime held-note overflow has its own resync path. A combined router-to-runtime overflow/disconnect integration test is still needed.
- Queue producer/consumer concurrency ownership is not established by the current API. Do not assume multiple callback contexts may call the router concurrently.

These are source-level integration gaps, not reproduced hardware failures. The new exact-head tests prove their declared isolated contracts only. See `docs/fm1une-midi-adapter-source-review.md` and the FM1UNE-MIDI-002/-003 catalogue entries.

## Moog Modeler 55 — source and test coverage

Reviewed sources:
- `web/fm1link.js`
- `tests/fm1link.test.js`
- `tests/fm1link.integration.test.js`
- `tests/fm1link.autoselect.test.js`
- `tests/run_all.sh` and `.github/workflows/ci.yml`

Coverage observed:
- `chooseDefaultPort()` and `refreshPorts()` implement unambiguous first-use selection and retain explicit-none choice.
- Autoselect tests cover one FM-1 input, multiple FM-1 inputs, explicit none, disconnected candidates, late discovery, disconnect without failover and same-ID reconnect.
- Integration tests cover input detach/rebind, output selection, output disconnect/reconnect callbacks and distinct USB/BLE output targeting.
- Unit tests cover output routing and use of an explicit captured output ID for Note On/Off after current selection changes.

Boundary:
- These are simulated Web MIDI ports in host tests. They are project-owned tests, not physical FM-1 USB/BLE evidence.
- The output-ID Note On/Off test proves the API can address the captured route; it does not, by itself, prove every caller stores and reuses the correct owner token across all lifecycle transitions.

## Roland S-760 × FM-1 — source and test coverage

Reviewed sources:
- `firmware/fm1/s760_fm1_app.c`
- `firmware/common/s760_key_state.h`
- `tests/s760_app_key_test.c`
- `tests/s760_key_state_test.c`

Coverage observed:
- The app captures note and MIDI channel per physical key at Note On.
- Note Off uses the captured note/channel even after selected part/channel or octave changes.
- Tests cover normal press/release, short taps, forced release, suppressed held keys, retrigger ordering and backup-stop release.
- Incoming MIDI receive-queue tests cover queue draining, queue pressure, wraparound and deterministic producer refill.

Boundary:
- The app uses the platform `midi_send` API and does not implement host MIDI port enumeration or a Web MIDI selection state machine.
- Queue tests use mocks. They do not prove physical USB/BLE port lifecycle or target concurrency/atomicity.

## Central disposition

- `ADAPTER-001` remains **EXISTING-CI** for the six central synthetic reference vectors only.
- Moog has the strongest project-local adapter lifecycle coverage.
- Roland has project-local Note On/Off ownership coverage, but no app-level port lifecycle contract.
- FM1UNE requires a dedicated adapter test harness before the same claims can be made for its implementation.
- No mapping profile is promoted to hardware-verified and no physical evidence is inferred.

## Recommended downstream test work (not performed)

1. FM1UNE: introduce an injectable Web MIDI access/port abstraction and tests for multiple inputs, output selection, explicit-none, output disconnect/reconnect and Note On/Off route ownership.
2. Moog: add a caller-level test that proves the active note ledger stores the output ID and reuses it on Note Off and disconnect cleanup.
3. Roland: keep port lifecycle outside this app-level contract unless the selected platform API exposes explicit port identity; retain existing key/channel ownership tests as the relevant coverage.

No downstream repository changes are made by this traceability document.


### PR #77 consolidated disconnect/resync candidate

PR #77 (head `d6187db9481a4584629780b17a5e237f03459dbb`) consolidates the #68/#70 native host and firmware router stack on main and adds a portable disconnect API plus end-to-end router-to-runtime tests. The new API resets parser state and queues a source-wide release event; the router is explicitly single-owner/single-thread confined. The tests cover the router/runtime transition for disconnect and global queue-overflow panic. Exact-head host validation passed in FM1U WebPlayer CI run [53229692669](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53229692669) and WebPlayer checks run [53229692690](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53229692690); CodeQL and isolated target probe also passed. Native iOS Host Swift/simulator workflow [53229692807](https://github.com/d5vnphr62h-lang/fm1une/actions/runs/53229692807) was still queued. This is PROJECT-CI evidence for the exact Draft head only, not current main or physical hardware. See catalogue entry `FM1UNE-MIDI-004`.
