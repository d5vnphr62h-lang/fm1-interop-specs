#!/usr/bin/env python3
"""Validate logical MIDI 1.0 event fixtures; not a production parser test."""
import json
from pathlib import Path

FIXTURE = Path(__file__).resolve().parents[1] / "test-vectors" / "midi-1.0-event-vectors.json"

CHANNEL_LENGTHS = {
    0x8: 3, 0x9: 3, 0xA: 3, 0xB: 3, 0xC: 2, 0xD: 2, 0xE: 3,
}
REALTIME_NAMES = {0xF8: "timing_clock", 0xFA: "start", 0xFB: "continue", 0xFC: "stop"}


def decode_logical_message(raw):
    """Decode one complete logical MIDI message, not USB/BLE transport framing."""
    if not raw:
        raise ValueError("empty MIDI message")
    status = raw[0]
    if status < 0x80 or status > 0xFF:
        raise ValueError("first byte is not a status byte")
    if 0x80 <= status <= 0xEF:
        family = status >> 4
        expected_length = CHANNEL_LENGTHS.get(family)
        if expected_length is None or len(raw) != expected_length:
            raise ValueError("invalid channel-voice message length")
        if any(byte < 0 or byte > 0x7F for byte in raw[1:]):
            raise ValueError("channel data bytes must be 7-bit")
        channel = (status & 0x0F) + 1
        a = raw[1]
        if family == 0x8:
            return {"message": "note_off", "channel": channel, "note": a, "velocity": raw[2]}
        if family == 0x9:
            if raw[2] == 0:
                return {"message": "note_off", "channel": channel, "note": a,
                        "source_encoding": "note_on_velocity_zero"}
            return {"message": "note_on", "channel": channel, "note": a, "velocity": raw[2]}
        if family == 0xB:
            return {"message": "control_change", "channel": channel,
                    "controller": a, "value": raw[2]}
        if family == 0xC:
            return {"message": "program_change", "channel": channel, "program": a}
        if family == 0xD:
            return {"message": "channel_pressure", "channel": channel, "pressure": a}
        if family == 0xE:
            return {"message": "pitch_bend", "channel": channel,
                    "value_14bit": raw[1] | (raw[2] << 7)}
        raise ValueError("channel-voice message family is not supported by this fixture profile")
    if status in REALTIME_NAMES:
        if len(raw) != 1:
            raise ValueError("system real-time messages in this profile are single-byte")
        return {"message": REALTIME_NAMES[status]}
    raise ValueError("system status is outside the declared fixture profile")


def validate_document(document):
    assert document["fixture_version"] == "1.0.0"
    assert document["scope"]["layer"].startswith("logical MIDI byte stream")
    excluded = set(document["scope"]["excluded"])
    assert "USB-MIDI event packet framing" in excluded
    assert "BLE-MIDI GATT packet framing and timestamps" in excluded
    vectors = document["vectors"]
    ids = [vector["id"] for vector in vectors]
    assert len(ids) == len(set(ids)), "duplicate vector IDs"
    assert len(vectors) == 14, f"expected 14 vectors, got {len(vectors)}"
    for vector in vectors:
        raw = bytes.fromhex(vector["bytes_hex"])
        actual = decode_logical_message(list(raw))
        expected = vector["expected"]
        assert actual == expected, f'{vector["id"]}: decoded {actual!r}, expected {expected!r}'
        assert vector["direction"] in ("device_to_host", "host_to_device", "both")
    assert [decode_logical_message([0xE0, lsb, msb])["value_14bit"]
            for lsb, msb in ((0, 0), (0, 64), (127, 127))] == [0, 8192, 16383]


def main():
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    validate_document(document)
    print(f"PASS: {len(document['vectors'])} logical MIDI 1.0 vectors validated; no production parser or transport was tested")


if __name__ == "__main__":
    main()
