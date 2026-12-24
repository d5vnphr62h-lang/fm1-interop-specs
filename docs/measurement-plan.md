# Measurement plan for transport limits

**Status: Proposal — nothing has been measured.**

## Goal

Set the values `SPEC.md` leaves open (reassembly timeout, response timeout, retry count, backoff), separately per profile.

| Profile | Host | Link |
|---|---|---|
| P1 | Android, Chrome | USB-MIDI |
| P2 | Android, Chrome | BLE-MIDI |
| P3 | iOS, Bluefy | BLE-MIDI |

## Prerequisites (need owner decisions)

- A measurement page that sends v0.3 frames and logs timestamps.
- A peer that reassembles and answers. Stage A uses a computer as peer, so no FM-1 firmware is touched. Stage B uses an FM-1 and needs separate approval; whether its current firmware can answer at all is unknown.
- Both tools are code, outside the current documentation phase.

Stage A results describe the host and link only. They are not FM-1 limits.

## Runs

Message payload sizes: 16, 128, 512 and 2032 bytes (1, 8, 32 and 127 frames).

| Run | What | Count per profile and size |
|---|---|---|
| R1 | Transfer with ACK, idle host | 1000 |
| R2 | Same, with the host under load (screen activity, audio playing) | 1000 |
| R3 | Screen locked or app in background during transfer | 20 |
| R4 | Link lost during transfer (unplug, out of range) | 20 |

Zero failures in 1000 transfers only shows a failure rate below about 0.3% (95% confidence).

## Record

- Device, OS, browser, peer, firmware versions, date.
- Per transfer: size, outcome, total time, time from last frame sent to response.
- At the receiver: largest gap between frames, lost, duplicated or reordered frames, real-time bytes seen.
- Negotiated BLE MTU and connection interval, where the platform exposes them.

Publish raw logs with the summary. Report median, 99th percentile and maximum.

## Deriving values (proposed rules)

- Reassembly timeout: at least 3 x the largest inter-frame gap in R1 and R2.
- Response timeout: at least 2 x the largest last-frame-to-response time.
- Retry count and backoff: from the observed failure rate and recovery time in R4.
- **Constraint:** the last retransmission must complete less than 30 s after the receiver first committed. Otherwise the completion cache has expired and the message can be committed twice. If measurements do not fit, change the retention in `SPEC.md` first.

## Result per profile

One table of values with a link to the logs. A profile without measurements keeps no values; numbers are not copied between profiles.
