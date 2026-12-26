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
    """Decode BLE-MIDI channel-voice/real-time messages in one GATT packet.

    Implements timestamp-low rollover and the optional timestamp on Running
    Status messages. Running Status is packet-local; SysEx/System Common remain
    outside this bounded fixture profile.
    """
    if not raw or any(not isinstance(b, int) or not 0 <= b <= 255 for b in raw):
        raise ValueError("BLE-MIDI packet must contain octets and a header")
    header = raw[0]
    if not (header & 0x80) or (header & 0x40):
        raise ValueError("BLE-MIDI header must have bit 7 set and reserved bit 6 clear")

    timestamp_high = header & 0x3F
    previous_timestamp_low = None
    previous_timestamp = None
    wraps = 0
    running_status = None
    previous_was_system = False
    i = 1
    events = []

    while i < len(raw):
        has_timestamp = bool(raw[i] & 0x80)
        if has_timestamp:
            timestamp_low = raw[i] & 0x7F
            if previous_timestamp_low is not None and timestamp_low < previous_timestamp_low:
                wraps += 1
                if wraps > 1:
                    raise ValueError("more than one timestamp-low rollover in a BLE-MIDI packet")
                timestamp_high = (timestamp_high + 1) & 0x3F
            previous_timestamp_low = timestamp_low
            previous_timestamp = (timestamp_high << 7) | timestamp_low
            i += 1
            if i >= len(raw):
                raise ValueError("timestamp byte is not followed by a MIDI message")
            first = raw[i]
            if not (first & 0x80):
                if running_status is None:
                    raise ValueError("timestamp is followed by data without Running Status")
                if previous_was_system:
                    # Timestamp is mandatory after a System message.
                    pass
                status = running_status
                length = 2 if (status >> 4) in (0xC, 0xD) else 3
                data_length = length - 1
                if i + data_length > len(raw):
                    raise ValueError("truncated BLE-MIDI Running Status message")
                data = raw[i:i + data_length]
                if any(b > 0x7F for b in data):
                    raise ValueError("BLE-MIDI Running Status data must be 7-bit")
                event = decode_logical_message([status, *data])
                i += data_length
                previous_was_system = False
            else:
                status = first
                if 0x80 <= status <= 0xEF:
                    running_status = status
                    length = 2 if (status >> 4) in (0xC, 0xD) else 3
                    if i + length > len(raw):
                        raise ValueError("truncated BLE-MIDI channel message")
                    message = raw[i:i + length]
                    if any(b > 0x7F for b in message[1:]):
                        raise ValueError("BLE-MIDI channel data must be 7-bit")
                    event = decode_logical_message(message)
                    i += length
                    previous_was_system = False
                elif 0xF8 <= status <= 0xFF:
                    if status not in REALTIME:
                        raise ValueError("BLE-MIDI real-time status is outside the fixture profile")
                    event = decode_logical_message([status])
                    i += 1
                    previous_was_system = True
                else:
                    running_status = running_status  # System Common does not cancel it.
                    raise ValueError("BLE-MIDI System Common/SysEx is outside this fixture profile")
        else:
            if running_status is None:
                raise ValueError("BLE-MIDI Running Status data has no preceding channel status in this packet")
            if previous_was_system:
                raise ValueError("Running Status after a System message requires a timestamp byte")
            status = running_status
            length = 2 if (status >> 4) in (0xC, 0xD) else 3
            data_length = length - 1
            if i + data_length > len(raw):
                raise ValueError("truncated BLE-MIDI Running Status message")
            data = raw[i:i + data_length]
            if any(b > 0x7F for b in data):
                raise ValueError("BLE-MIDI Running Status data must be 7-bit")
            event = decode_logical_message([status, *data])
            i += data_length
            previous_was_system = False

        events.append({"timestamp_13bit_ms": previous_timestamp, "event": event})

    if not events:
        raise ValueError("empty BLE-MIDI packet")
    return events



def decode_usb_event_packets(packets):
    """Decode USB-MIDI Event Packet sequences with per-cable SysEx reassembly."""
    sysex_by_cable = {}
    events = []
    for raw in packets:
        if len(raw) != 4 or any(not isinstance(b, int) or not 0 <= b <= 255 for b in raw):
            raise ValueError("USB-MIDI Event Packet must contain exactly four octets")
        cable, cin = raw[0] >> 4, raw[0] & 0x0F
        midi = raw[1:]
        active = cable in sysex_by_cable

        if cin == 0x4:
            if not active:
                if midi[0] != 0xF0:
                    raise ValueError("USB SysEx sequence must begin with F0")
                data = [0xF0]
                event = {"cable": cable, "event": {"message": "sysex", "data": data}}
                sysex_by_cable[cable] = (data, event)
                events.append(event)
                chunk = midi[1:]
            else:
                data, event = sysex_by_cable[cable]
                chunk = midi
            if any(b > 0x7F for b in chunk):
                raise ValueError("USB SysEx continuation bytes must be 7-bit data")
            data.extend(chunk)
        elif cin in (0x5, 0x6, 0x7):
            count = cin - 4
            ending = midi[:count]
            if any(midi[count:]):
                raise ValueError("unused USB SysEx packet padding must be zero")
            if active:
                data, event = sysex_by_cable[cable]
                if ending[-1] != 0xF7 or any(b > 0x7F for b in ending[:-1]):
                    raise ValueError("USB SysEx termination must end with F7 after 7-bit data")
                data.extend(ending[:-1])
                data.append(0xF7)
                sysex_by_cable.pop(cable)
            else:
                if count < 2 or ending[0] != 0xF0 or ending[-1] != 0xF7:
                    raise ValueError("single-packet USB SysEx must contain F0 and terminate with F7")
                if any(b > 0x7F for b in ending[1:-1]):
                    raise ValueError("USB SysEx data bytes must be 7-bit")
                data = list(ending)
                events.append({"cable": cable, "event": {"message": "sysex", "data": data}})
        elif cin == 0xF and midi[0] in REALTIME and midi[1:] == [0, 0]:
            events.append({"cable": cable, "event": decode_logical_message([midi[0]])})
        else:
            if active:
                raise ValueError("non-real-time USB event interleaved into active SysEx on the same cable")
            events.append(decode_usb_event_packet(raw))

    if sysex_by_cable:
        raise ValueError("incomplete USB SysEx sequence at end of packet stream")
    return events



def decode_ble_midi_sysex_packets(packets):
    """Reassemble one BLE-MIDI SysEx stream across GATT packets.

    A continuation packet starts with its header and then un-timestamped SysEx
    data. Timestamp bytes are required before System Real-Time and EOX.
    """
    sysex_data = None
    sysex_event = None
    events = []
    for packet_index, raw in enumerate(packets):
        if not raw or any(not isinstance(b, int) or not 0 <= b <= 255 for b in raw):
            raise ValueError("BLE-MIDI packet must contain octets and a header")
        header = raw[0]
        if not (header & 0x80) or (header & 0x40):
            raise ValueError("BLE-MIDI header must have bit 7 set and reserved bit 6 clear")
        timestamp_high = header & 0x3F
        previous_low = None
        wraps = 0
        i = 1

        if sysex_data is None:
            if i >= len(raw) or not (raw[i] & 0x80):
                raise ValueError("BLE-MIDI SysEx start requires a timestamp byte")
            start_low = raw[i] & 0x7F
            previous_low = start_low
            i += 1
            if i >= len(raw) or raw[i] != 0xF0:
                raise ValueError("BLE-MIDI SysEx stream must begin with timestamp then F0")
            i += 1
            sysex_data = [0xF0]
            sysex_event = {"cable": 0, "event": {"message": "sysex", "data": sysex_data}}
            events.append(sysex_event)

        if i >= len(raw):
            raise ValueError("BLE-MIDI SysEx packet contains no payload")
        while i < len(raw):
            byte = raw[i]
            if byte < 0x80:
                if sysex_data is None:
                    raise ValueError("BLE-MIDI SysEx continuation has no active message")
                sysex_data.append(byte)
                i += 1
                continue

            timestamp_low = byte & 0x7F
            if previous_low is not None and timestamp_low < previous_low:
                wraps += 1
                if wraps > 1:
                    raise ValueError("more than one timestamp-low rollover in a BLE-MIDI packet")
                timestamp_high = (timestamp_high + 1) & 0x3F
            previous_low = timestamp_low
            timestamp = (timestamp_high << 7) | timestamp_low
            i += 1
            if i >= len(raw):
                raise ValueError("BLE-MIDI timestamp in SysEx stream is not followed by a status")
            status = raw[i]
            if status == 0xF7:
                sysex_data.append(0xF7)
                sysex_data = None
                sysex_event = None
                i += 1
                if i != len(raw):
                    raise ValueError("unexpected bytes after BLE-MIDI SysEx EOX in this fixture profile")
            elif status in REALTIME:
                events.append({"cable": 0, "event": decode_logical_message([status]), "timestamp_13bit_ms": timestamp})
                i += 1
            else:
                raise ValueError("only timestamped System Real-Time or EOX may interrupt BLE-MIDI SysEx")

    if sysex_data is not None:
        raise ValueError("incomplete BLE-MIDI SysEx sequence at end of packet stream")
    if not events:
        raise ValueError("empty BLE-MIDI SysEx packet sequence")
    return events

def encode_usb_event_packet(cable, message):
    """Encode one supported logical MIDI message as a four-byte USB Event Packet."""
    if not isinstance(cable, int) or not 0 <= cable <= 15:
        raise ValueError("USB cable number must be in range 0..15")
    if not message or any(not isinstance(b, int) or not 0 <= b <= 255 for b in message):
        raise ValueError("MIDI message must contain octets")
    status = message[0]
    if 0x80 <= status <= 0xEF:
        cin = status >> 4
        if cin not in CHANNEL_CIN:
            raise ValueError("MIDI message status is outside the USB fixture profile")
        length = 2 if cin in (0xC, 0xD) else 3
        if len(message) != length:
            raise ValueError("wrong MIDI channel-message length")
        if any(b > 0x7F for b in message[1:]):
            raise ValueError("MIDI data bytes must be 7-bit")
        decode_logical_message(message)
        payload = list(message) + [0] * (3 - length)
    elif status in REALTIME and len(message) == 1:
        cin, payload = 0xF, [status, 0, 0]
        decode_logical_message(message)
    else:
        raise ValueError("MIDI message is outside the USB fixture profile")
    return [(cable << 4) | cin, *payload]


def encode_ble_midi_packet(messages):
    """Encode timestamped logical messages into one BLE-MIDI packet.

    timestampHigh is taken from the first event. A single timestampLow wrap
    within the packet is represented by the BLE-MIDI rollover rule.
    """
    if not messages:
        raise ValueError("at least one timestamped MIDI message is required")
    normalized = []
    wraps = 0
    previous_timestamp = None
    previous_low = None
    for timestamp, message in messages:
        if not isinstance(timestamp, int) or not 0 <= timestamp <= 0x1FFF:
            raise ValueError("BLE-MIDI timestamp must be a 13-bit unsigned value")
        if not message or any(not isinstance(b, int) or not 0 <= b <= 255 for b in message):
            raise ValueError("MIDI message must contain octets")
        status = message[0]
        if 0x80 <= status <= 0xEF:
            length = 2 if (status >> 4) in (0xC, 0xD) else 3
            if len(message) != length or any(b > 0x7F for b in message[1:]):
                raise ValueError("invalid or unsupported channel message")
            decode_logical_message(message)
        elif status in REALTIME and len(message) == 1:
            decode_logical_message(message)
        else:
            raise ValueError("MIDI message is outside the BLE fixture profile")
        low = timestamp & 0x7F
        if previous_low is not None and low < previous_low:
            wraps += 1
            if wraps > 1:
                raise ValueError("more than one timestamp-low rollover in a BLE-MIDI packet")
        if previous_timestamp is not None:
            delta = (timestamp - previous_timestamp) & 0x1FFF
            if delta >= 0x1000:
                raise ValueError("BLE-MIDI timestamps must be monotonically increasing within the packet")
        normalized.append((timestamp, list(message)))
        previous_timestamp = timestamp
        previous_low = low

    timestamp_high = normalized[0][0] >> 7
    output = [0x80 | timestamp_high]
    for timestamp, message in normalized:
        output.append(0x80 | (timestamp & 0x7F))
        output.extend(message)
    return output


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
    for sequence in document.get("usb_sysex_sequences", []):
        decoded = decode_usb_event_packets([
            list(bytes.fromhex(packet)) for packet in sequence["packets_hex"]
        ])
        assert decoded == sequence["expected"], f'{sequence["id"]}: {decoded!r}'
    for sequence in document.get("ble_sysex_sequences", []):
        decoded = decode_ble_midi_sysex_packets([
            list(bytes.fromhex(packet)) for packet in sequence["packets_hex"]
        ])
        assert decoded == sequence["expected"], f'{sequence["id"]}: {decoded!r}'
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
(cable, message):
    """Encode one supported logical MIDI message as a four-byte USB Event Packet."""
    if not isinstance(cable, int) or not 0 <= cable <= 15:
        raise ValueError("USB cable number must be in range 0..15")
    if not message or any(not isinstance(b, int) or not 0 <= b <= 255 for b in message):
        raise ValueError("MIDI message must contain octets")
    status = message[0]
    if 0x80 <= status <= 0xEF:
        cin = status >> 4
        if cin not in CHANNEL_CIN:
            raise ValueError("MIDI message status is outside the USB fixture profile")
        length = 2 if cin in (0xC, 0xD) else 3
        if len(message) != length:
            raise ValueError("wrong MIDI channel-message length")
        if any(b > 0x7F for b in message[1:]):
            raise ValueError("MIDI data bytes must be 7-bit")
        decode_logical_message(message)
        payload = list(message) + [0] * (3 - length)
    elif status in REALTIME and len(message) == 1:
        cin, payload = 0xF, [status, 0, 0]
        decode_logical_message(message)
    else:
        raise ValueError("MIDI message is outside the USB fixture profile")
    return [(cable << 4) | cin, *payload]


def encode_ble_midi_packet(messages):
    """Encode timestamped logical messages into one BLE-MIDI packet.

    timestampHigh is taken from the first event. A single timestampLow wrap
    within the packet is represented by the BLE-MIDI rollover rule.
    """
    if not messages:
        raise ValueError("at least one timestamped MIDI message is required")
    normalized = []
    wraps = 0
    previous_timestamp = None
    previous_low = None
    for timestamp, message in messages:
        if not isinstance(timestamp, int) or not 0 <= timestamp <= 0x1FFF:
            raise ValueError("BLE-MIDI timestamp must be a 13-bit unsigned value")
        if not message or any(not isinstance(b, int) or not 0 <= b <= 255 for b in message):
            raise ValueError("MIDI message must contain octets")
        status = message[0]
        if 0x80 <= status <= 0xEF:
            length = 2 if (status >> 4) in (0xC, 0xD) else 3
            if len(message) != length or any(b > 0x7F for b in message[1:]):
                raise ValueError("invalid or unsupported channel message")
            decode_logical_message(message)
        elif status in REALTIME and len(message) == 1:
            decode_logical_message(message)
        else:
            raise ValueError("MIDI message is outside the BLE fixture profile")
        low = timestamp & 0x7F
        if previous_low is not None and low < previous_low:
            wraps += 1
            if wraps > 1:
                raise ValueError("more than one timestamp-low rollover in a BLE-MIDI packet")
        if previous_timestamp is not None:
            delta = (timestamp - previous_timestamp) & 0x1FFF
            if delta >= 0x1000:
                raise ValueError("BLE-MIDI timestamps must be monotonically increasing within the packet")
        normalized.append((timestamp, list(message)))
        previous_timestamp = timestamp
        previous_low = low

    timestamp_high = normalized[0][0] >> 7
    output = [0x80 | timestamp_high]
    for timestamp, message in normalized:
        output.append(0x80 | (timestamp & 0x7F))
        output.extend(message)
    return output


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
    for sequence in document.get("usb_sysex_sequences", []):
        decoded = decode_usb_event_packets([
            list(bytes.fromhex(packet)) for packet in sequence["packets_hex"]
        ])
        assert decoded == sequence["expected"], f'{sequence["id"]}: {decoded!r}'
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
