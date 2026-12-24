# Transport profiles

**Status: Proposal — Not Implemented / Not Hardware-Validated**

## USB-MIDI 1.0

USB-MIDI Event Packets are transport packets with cable/CIN metadata and up to three MIDI bytes. The adapter must decode packet framing and CIN semantics, then pass the resulting MIDI byte stream to the common SysEx decoder. Raw USB-MIDI Event Packets must not be passed directly to the SysEx frame parser.

## BLE-MIDI

BLE-MIDI uses GATT packet framing and timestamp information. The adapter must parse BLE-MIDI packet headers/timestamps and reconstruct the MIDI byte stream before common SysEx parsing. BLE-MIDI framing is not equivalent to USB-MIDI Event Packet framing.

## Shared contract

After transport decoding, both adapters expose an ordered MIDI byte stream with explicit connection lifecycle and bounded buffering. The common SysEx decoder recognizes complete F0 ... F7 messages.

## Profiles requiring empirical limits

No numerical payload, timeout, retry, or latency limits are asserted yet. Measure these targets separately:

- Android Chrome over USB-MIDI.
- Android Chrome over BLE-MIDI.
- iOS Bluefy over BLE-MIDI.

Record device, OS, browser, firmware, transport, message size, throughput, loss/retry behavior, and measured latency boundary.

## Latency terminology

A 10 ms target is ambiguous unless its boundary is specified. Report DSP processing latency, transport one-way latency, and end-to-end request/response round-trip latency separately.
