# Architecture and data path

**Status: Proposal — Not Implemented / Not Hardware-Validated**

## Receive path

    USB-MIDI Event Packets ─┐
                            ├─> transport-specific decoding
    BLE-MIDI GATT frames ───┘
            -> normalized MIDI byte stream
            -> SysEx stream decoder (F0 ... F7)
            -> bounded RX buffer
            -> frame parser
            -> bounded reassembler / transaction state
            -> application validation
            -> explicit application commit

Transport framing must not leak into the common SysEx parser. USB-MIDI Event Packets carry CIN information; BLE-MIDI framing and timestamps have separate rules. Normalize each transport independently.

## Execution contexts

- Transport callbacks may enqueue bytes into a bounded receive path.
- Parsing and reassembly run in a non-audio context.
- Application validation and commit run outside audio/DSP ISR and callback contexts.
- Audio/DSP callbacks consume only already-committed, synchronized state.

## State isolation

A received frame is not an application update. A fully reassembled message is not automatically trusted application data. The application validates the complete object and explicitly commits it. Invalid, incomplete, timed-out, or conflicting transfers must not partially mutate active state.

## Connection lifecycle

On disconnect, release or invalidate the connection's partial transaction state. On reconnect, do not silently continue an old partial transfer. Port selection and transport adapter restoration are separate from protocol reassembly.

This repository contains contracts and fixtures only. It does not provide production adapters, parser code, shared headers, or firmware.
