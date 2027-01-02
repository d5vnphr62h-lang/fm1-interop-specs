# Roland S-760 × FM-1 — external sample-host transport feasibility notes
Date: 2026-12-27
Status: Research note / NOT an implementation decision
Project: `rs760-for-fm1` only. Keep separate from M55 and FM Tune.

## Purpose

The Roland S-760 emulation has an external sample-library/host requirement because the FM-1 has limited internal storage and no currently established SD expansion path. This note examines whether the FM-1's exposed transports can carry continuous PCM sample data. It does not select a protocol and does not claim that any transport has been validated for this purpose.

## Current Roland project state inspected

- PR #29, `[Draft] Rebuild FM-1 control surface and mobile layout`, remains open and Draft.
- Exact HEAD: `40b117ddb6ad97edd7767ce876bd06d5a1402b57`.
- Base: `fix/s760-wav-import-library-loading-final-2026-12-26`, base SHA `5aa063a3f09bcbd4bd5d643452dc145a1950ab9a`.
- Three GitHub check runs attached to that exact HEAD reported success: `web-and-pcm-host`, `deploy-preview`, and the other `web-and-pcm-host` check run. Workflow run IDs: `51991890116`, `51991888166`, `51991888225`.
- This is CI evidence for that commit, not physical iPhone Safari / Android Chrome validation, not hardware audio validation, and not sample-host transport validation.
- PR #29's browser tests exercise the chassis fit at six viewports, 27 keys, encoder drag, function-key navigation and octave changes. The workflow also runs the WAV import/key browser test.
- No merge, firmware flash or product-code edit was performed during this research.

## What the public FM-1 material establishes

M-VAVE's product page lists USB Type-C, BLE MIDI and 3.5 mm MIDI IN. It does not specify a general-purpose PCM streaming protocol or USB Audio Class endpoint direction in the product specification. The 3.5 mm jack is MIDI IN, not a documented audio/sample input.

M-VAVE's own launch-video description says USB-C is a composite USB Audio + USB MIDI device and mentions Bluetooth audio/backing-track playback. That is useful evidence that audio-related USB/Bluetooth functions exist in at least the advertised stock product experience, but it does not establish:
- that a custom firmware can receive USB Audio PCM from a phone/tablet host;
- the USB Audio Class version, endpoint direction, sample formats, channel count or supported rates;
- whether the stock Bluetooth audio path can be retained alongside a custom S-760 firmware;
- whether the AC7911B8 USB stack and available firmware SDK expose the needed isochronous endpoint and buffering controls.

Sources:
- M-VAVE product page: https://www.m-vave.com/product?id=fm-1
- M-VAVE launch video description: https://www.youtube.com/watch?v=fwt7fRni09s
- FM-1 manual (MIDI connectivity section): https://manuals.plus/m/fed77eccf0549da2237168c69eb42e9a00fb34239d9440cbeae1bbc9143dd9ea
- USB MIDI 1.0 background: https://github.com/rppicomidi/usb_midi_host
- BLE MIDI 1.0 specification copy: https://www.hangar42.nl/wp-content/uploads/2017/10/BLE-MIDI-spec.pdf

## Transport assessment

### USB MIDI 1.0 / SysEx
Not suitable as an assumed continuous PCM transport. USB-MIDI 1.0 packages MIDI messages into 32-bit USB-MIDI event packets; it transports MIDI semantics, not an isochronous audio stream. The original serial MIDI data rate is 31.25 kbit/s. A proprietary SysEx PCM tunnel would require custom fragmentation, flow control, retransmission, sequencing and jitter buffering, and would still need a measured sustainable data rate. Do not equate USB bulk endpoint capability with an application-level PCM path.

### BLE MIDI
Not suitable for continuous PCM sample streaming. BLE MIDI is packet/timestamp oriented; the specification describes connection-interval batching (15 ms or less requested) and explicitly warns that wireless delivery delay can unexpectedly increase latency and jitter. It is suitable for control events, not a reliable basis for sustained multichannel sample data.

### USB Audio Class (UAC)
This is the most promising transport hypothesis to investigate, not a confirmed solution. A phone/tablet/computer could potentially act as USB host and send PCM to the FM-1 if the FM-1 enumerates as a USB Audio device with an isochronous OUT endpoint and custom firmware can expose and service that endpoint. The public marketing material's composite USB Audio claim is insufficient to prove that exact direction or custom-firmware accessibility. Confirm descriptors, endpoint direction, supported rates/formats, clocking, buffer sizes and SDK APIs before designing the sample-host protocol.

### Bluetooth audio
The stock FM-1 advertises Bluetooth audio/backing-track capability in launch material. It is not established that custom firmware can retain this stack, that it exposes raw PCM blocks to the S-760 engine, or that it supports the required sample-accurate multi-voice source semantics. Treat as investigate-only.

### External audio interface / analog input
The FM-1 has a headphone/audio output and documented MIDI input; no documented line-level sample input is established by the sources above. Analog loopback would be lossy, stereo/multichannel limited, and not a sample-accurate digital sample source. Reject as the primary sampler transport unless new hardware evidence changes the premise.

## Required measurements before protocol selection

A transport prototype must measure, on the actual FM-1 and intended phone/tablet host:

1. Sustained PCM throughput in bytes/s, separately for mono/stereo and target sample rates.
2. Worst-case delivery gap and jitter distribution, not just average throughput.
3. End-to-end buffering latency from host block submission to PCM consumption.
4. Startup latency for a cold sample and for a cached/preloaded sample head.
5. Concurrent voice scaling and contention with display, MIDI, control scanning and audio output.
6. Disconnect, reconnect, host sleep, cable removal, radio interference and malformed/truncated packet recovery.
7. Clock drift and resampling behaviour over a long playback interval.
8. CPU, RAM and stack cost on the FM-1 target, with audio deadline/dropout counters.
9. Whether the sample data path can coexist with USB MIDI control and power/battery constraints.

Suggested initial benchmark payloads (test vectors, not product requirements): 44.1 kHz mono PCM16 = 88,200 bytes/s; 44.1 kHz stereo PCM16 = 176,400 bytes/s; 48 kHz mono PCM16 = 96,000 bytes/s; 48 kHz stereo PCM16 = 192,000 bytes/s. Add protocol framing, metadata, retries and safety margin on top. These figures are arithmetic payload rates only and do not prove any transport can deliver them.

## Reusable architecture patterns from sampler references

From Optimist and LinuxSampler, the Roland project can investigate/adapt:
- preload sample attack/head data in RAM so Note On does not wait for remote I/O;
- one bounded ring per active streaming voice, or a rigorously budgeted shared-block equivalent;
- a non-audio producer/refill task and a strictly non-blocking audio consumer;
- explicit stream lifecycle states and generation/handle IDs so late packets cannot feed a reused voice;
- deadline-aware refill prioritisation by least remaining buffered time;
- bounded packet/block sizes, explicit sequence numbers, checksums and timeout/retry policy;
- deterministic starvation behaviour (fade/terminate safely; never replay stale buffer contents);
- an all-or-nothing memory plan that refuses a requested voice/sample configuration if the required buffers do not fit;
- telemetry for ring low-water marks, underruns, late blocks, CRC errors, reconnects and worst-case delivery gaps.

These are design patterns, not copied implementation code. Optimist's SD driver is not directly reusable on the current FM-1 hardware. LinuxSampler's desktop threading and storage assumptions are not portable as-is.

## Roland-specific decision register

- ADOPT as design principles: RAM head preload; bounded per-voice buffering; non-blocking audio consumption; explicit stream states/ownership; underrun telemetry; deterministic starvation handling; strict memory admission.
- ADAPT: LinuxSampler's create/delete stream lifecycle and least-buffered-first refill scheduler for a small FM-1 task model and a remote source.
- REJECT as assumptions: USB-MIDI SysEx is adequate PCM transport; BLE MIDI is adequate PCM transport; stock Bluetooth audio automatically exposes sample PCM to custom firmware; USB Audio marketing claim proves a custom-firmware USB Audio sink; external host throughput is adequate without measurements.
- INVESTIGATE: USB Audio Class OUT endpoint support in the AC7911B8 SDK/stock descriptors; whether USB composite audio can coexist with MIDI under custom firmware; Bluetooth audio stack availability and PCM callback; phone-as-USB-host compatibility on iOS/Android; external host reconnect and clock synchronisation.

## Evidence labels

- Source-inspected: Optimist and LinuxSampler code paths and tests cited in the cross-project field study.
- Documented: public M-VAVE product page, launch video description and FM-1 manual statements.
- Arithmetic: PCM payload rates above.
- UNVERIFIED: exact FM-1 USB Audio endpoint descriptors/direction under current stock firmware; custom firmware access to UAC; BT audio PCM access under custom firmware; real throughput/latency/jitter; multi-voice remote streaming.
- HARDWARE-PENDING: all measurements on a physical FM-1 with the intended host device.

## Handoff to Roland project

The next Roland engineering step should be a transport capability audit before a sample-host protocol is frozen. Obtain/inspect USB descriptors and the exact SDK/stock USB Audio implementation, then build a minimal one-stream PCM loopback benchmark. Keep BLE MIDI for control unless a separate non-MIDI BLE audio/data service is identified and measured. Do not implement PCM over SysEx based only on theoretical USB bulk capacity.

No product repository was changed by this note. This file is research documentation only.
