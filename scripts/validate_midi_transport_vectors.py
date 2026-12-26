#!/usr/bin/env python3
"""Validate a deliberately bounded USB-MIDI 1.0 / BLE-MIDI 1.0 RX fixture profile.

This is transport-fixture validation, not a production transport implementation.
SysEx and System Common packet forms remain out of profile.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_midi_vectors import decode_logical_message

FIXTURE = Path(__file__).resolve().parents[1] / "test-vectors" / "midi-transport-vectors.json"
CHANNEL_CIN = {0x8: 0x8, 0x9: 0x9, 0xB: 0xB, 0xC: 0xC, 0xD: 0xD, 0xE: 0xE}
REALTIME = {0xF8, 0xFA, 0xFB, 0xFC}


def decode_usb_event_packet(raw):
    """Decode one 4-byte USB-MIDI Event Packet in the supported profile."""
    if len(raw) != 4 or any(not isinstance(b, int) or not 0 <= b <= 255 for b in raw):
        raise ValueError("USB-MIDI Event Packet must contain exactly four octets")
    cable, cin = raw[0] >> 4, raw[0] & 0x0F
    midi = raw[1:]
    if cin in CHANNEL_CIN:
        status = midi[0]
        if status < 0x80 or status > 0xEF or (status >> 4) != CHANNEL_CIN[cin]:
            raise ValueError("USB CIN does not match MIDI channel status")
        length = 2 if cin in (0xC, 0xD) else 3
        if any(b > 0x7F for b in midi[1:length]):
            raise ValueError("USB-MIDI channel data must be 7-bit")
        if length == 2 and midi[2] != 0:
            raise ValueError("unused USB-MIDI padding byte must be zero")
        event = decode_logical_message(midi[:length])
    elif cin == 0xF:
        if midi[0] not in REALTIME or midi[1:] != [0, 0]:
            raise ValueError("CIN F profile accepts supported one-byte real-time messages with zero padding")
        event = decode_logical_message([midi[0]])
    else:
        raise ValueError("USB CIN is outside this channel-voice/real-time fixture profile")
    return {"cable": cable, "event": event}


def decode_ble_midi_packet(raw):
    """Decode one BLE-MIDI packet with per-message timestamps and channel running status.

    This profile accepts channel-voice messages and the declared real-time subset.
    Running status is scoped to one BLE packet. SysEx/System Common are excluded.
    """
    if not raw or any(not isinstance(b, int) or not 0 <= b <= 255 for b in raw):
        raise ValueError("BLE-MIDI packet must contain octets and a header")
    header = raw[0]
    if not (header & 0x80) or (header & 0x40):
        raise ValueError("BLE-MIDI header must have bit 7 set and reserved bit 6 clear")
    timestamp_high = header & 0x3F
    i = 1
    running_status = None
    events = []
    while i < len(raw):
        timestamp_byte = raw[i]
        if not (timestamp_byte & 0x80):
            raise ValueError("expected BLE-MIDI timestamp byte")
        timestamp = (timestamp_high << 7) | (timestamp_byte & 0x7F)
        i += 1
        if i >= len(raw):
            raise ValueError("timestamp byte is not followed by a MIDI message")
        first = raw[i]
        if first & 0x80:
            if 0xF8 <= first <= 0xFF:
                if first not in REALTIME:
                    raise ValueError("BLE-MIDI real-time status is outside the fixture profile")
                event = decode_logical_message([first])
                i += 1
            elif 0x80 <= first <= 0xEF:
                running_status = first
                length = 2 if (first >> 4) in (0xC, 0xD) else 3
                if i + length > len(raw):
                    raise ValueError("truncated BLE-MIDI channel message")
                message = raw[i:i + length]
                if any(b > 0x7F for b in message[1:]):
                    raise ValueError("BLE-MIDI channel data must be 7-bit")
                event = decode_logical_message(message)
                i += length
            else:
                running_status = None
                raise ValueError("BLE-MIDI System Common/SysEx is outside this fixture profile")
        else:
            if running_status is None:
                raise ValueError("BLE-MIDI running-status data has no preceding channel status in this packet")
            length = 2 if (running_status >> 4) in (0xC, 0xD) else 3
            data_length = length - 1
            if i + data_length > len(raw):
                raise ValueError("truncated BLE-MIDI running-status message")
            data = raw[i:i + data_length]
            if any(b > 0x7F for b in data):
                raise ValueError("BLE-MIDI running-status data must be 7-bit")
            event = decode_logical_message([running_status, *data])
            i += data_length
        events.append({"timestamp_13bit_ms": timestamp, "event": event})
    if not events:
        raise ValueError("empty BLE-MIDI packet")
    return events


def validate_document(document):
    assert document["fixture_version"] == "1.0.0"
    assert document["status"].startswith("Proposed")
    usb_ids = [v["id"] for v in document["usb_midi"]]
    ble_ids = [v["id"] for v in document["ble_midi"]]
    assert len(usb_ids) == len(set(usb_ids))
    assert len(ble_ids) == len(set(ble_ids))
    assert len(document["usb_midi"]) >= 7
    assert len(document["ble_midi"]) >= 4
    for vector in document["usb_midi"]:
        decoded = decode_usb_event_packet(list(bytes.fromhex(vector["packet_hex"])))
        assert decoded == vector["expected"], f'{vector["id"]}: {decoded!r}'
    for vector in document["ble_midi"]:
        decoded = decode_ble_midi_packet(list(bytes.fromhex(vector["packet_hex"])))
        assert decoded == vector["expected"], f'{vector["id"]}: {decoded!r}'
    # Cross-transport semantic equivalence: ignore USB cable and BLE timestamp metadata.
    expected_by_name = {}
    for vector in document["usb_midi"]:
        expected_by_name[vector["logical_case"]] = vector["expected"]["event"]
    for vector in document["ble_midi"]:
        actual = [item["event"] for item in decode_ble_midi_packet(list(bytes.fromhex(vector["packet_hex"])))]
        if vector["logical_case"] in expected_by_name:
            assert actual == [expected_by_name[vector["logical_case"]]], (
                f'{vector["id"]}: USB/BLE logical event mismatch'
            )


def main():
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    validate_document(document)
    print(f"PASS: {len(document['usb_midi'])} USB-MIDI and {len(document['ble_midi'])} BLE-MIDI transport fixtures validated; no physical transport was tested")


if __name__ == "__main__":
    main()
