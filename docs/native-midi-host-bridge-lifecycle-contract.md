# Native MIDI host bridge lifecycle contract

**Status:** proposed cross-project host contract, derived from FM1UNE Draft PR #77; not production conformance or a shared implementation.

**Source attribution:** `d5vnphr62h-lang/fm1une` PR #77, head `d6187db9481a4584629780b17a5e237f03459dbb`, including the iOS CoreMIDI/WKWebView bridge and JavaScript adapter. The FM1UNE code and its message schema remain project-owned.

## Why this belongs in InterSpecs

A browser page and a native operating-system MIDI service have different permission, endpoint, lifecycle and trust boundaries. On iOS, browser Web MIDI is not a dependable access path; a WKWebView host may provide CoreMIDI through a native bridge. M55 may reuse the contract ideas for its own WebPlayer host, but must not import FM1UNE's project CC map, message protocol or runtime.

## Generic lifecycle contract

A native MIDI host adapter should expose explicit, observable states rather than treating bridge-object presence as successful MIDI access:

1. **UNAVAILABLE** — no supported host bridge or browser MIDI API.
2. **IDLE** — host bridge exists, but access has not been requested or granted.
3. **REQUESTING** — access/permission request is pending.
4. **READY** — permission is granted and endpoint enumeration completed; this does not imply a selected route.
5. **CONNECTED** — a named input and/or output endpoint is selected and open.
6. **DEGRADED** — an endpoint disappeared, a send failed, or the host lost its session; affected routes are invalidated.
7. **CLOSED** — explicit teardown completed; callbacks and native resources are released.

The implementation may use different internal names, but its externally observable transitions and failure states must be testable.

## Required invariants

- Access permission, endpoint enumeration, endpoint selection and active data flow are separate facts.
- Input and output endpoint identities are explicit. Do not infer a paired input/output from names or array order.
- Use stable native endpoint identity when the OS exposes one. If the host can only provide session-scoped IDs, document reconnect behavior and do not claim cross-session stability.
- A sole unambiguous output may be selected by an explicitly documented policy. Multiple unpaired outputs must remain unselected until the user or a verified pairing rule resolves them.
- Disconnect invalidates only affected endpoint routes, releases notes owned by the affected input, resets partial parser state, and never silently fails over to another endpoint.
- Reconnect may restore a route only under a documented identity/reselection rule. A new endpoint must not inherit stale note ownership.
- Failed outbound writes are surfaced to the caller; a failed write must not leave a stale echo-suppression token or a false connected state.
- Close is idempotent and releases native ports, callbacks, observers and script handlers.
- Native-to-page messages are validated and delivered through a fixed receiver on the appropriate UI thread. Page-originated requests are restricted to the configured trusted origin/main frame and an allow-listed message schema.
- The bridge validates message type, request correlation, endpoint ownership, byte count and MIDI data ranges before touching native MIDI APIs.
- The host documents message-size/rate bounds and does not evaluate arbitrary page-provided JavaScript.

## iOS/CoreMIDI profile notes from FM1UNE #77

FM1UNE's candidate uses a versioned WKWebView bridge, Swift CoreMIDI service, asynchronous request/reply for access and send, callbacks for input data and endpoint state changes, and explicit close. Its source review also records:

- The host can expose session-scoped opaque endpoint IDs; a paired input/output `groupId` is absent unless the host can establish the relation.
- The WebPlayer therefore permits a single-output fallback but leaves multiple unpaired outputs unset.
- Native messages are constrained to the expected page origin/main frame and validated channel-voice bytes.
- The host must not interpolate page data into JavaScript source; it calls a fixed receiver with safely serialized data.
- The first Swift/simulator workflow attempt on the reviewed PR #77 head had a cancelled Swift-core-test job while the simulator build succeeded. The cancelled job was rerun; Swift-core tests, JavaScript bridge bootstrap, shared MIDI validator and the iOS Simulator build all completed successfully. The final workflow run concluded SUCCESS. This remains simulator/host evidence, not physical iPhone/FM-1 acceptance.

These are attributed FM1UNE source observations, not universal CoreMIDI requirements. A M55 host adapter needs its own security review, lifecycle tests and exact-head native build/test evidence.

## Acceptance and evidence

A host implementation should test at least:

- permission denied, delayed and granted paths;
- bridge present but no access, no endpoints and endpoints not selected;
- input-only, output-only, one paired pair, one unpaired output and multiple ambiguous outputs;
- endpoint hot-plug, disconnect during held notes, reconnect with same and changed identity;
- send success/failure, malformed messages, wrong origin/frame, unknown port and oversized/rate-limited requests;
- idempotent close and cleanup after view destruction.

Classify native simulator/build tests as host evidence (L1–L3 according to the test). Physical USB/BLE pairing and MIDI traffic remain L4; project WebPlayer/DAW end-to-end remains L5. No host test substitutes for physical FM-1 acceptance.

## M55 boundary

Potential M55 use is limited to its iOS WebPlayer host-access and endpoint-lifecycle boundary. M55 must keep its own firmware MIDI profile, panel CC/button mappings, note ownership implementation, DSP and UI semantics. No FM1UNE runtime dependency is introduced.
