#!/usr/bin/env python3
"""Validate independent USB-MIDI/BLE-MIDI encoder golden vectors.

This checks the repository's fixture-profile encoder functions against literal
expected transport bytes. It is not a production implementation or hardware test.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_midi_transport_vectors as transport

FIXTURE = Path(__file__).resolve().parents[1] / "test-vectors" / "midi-transport-encoder-vectors.json"


def octets(value):
    return list(bytes.fromhex(value))


def validate_document(document):
    if document.get("fixture_version") != "1.0.0":
        raise ValueError("unsupported encoder fixture version")
    all_ids = []
    for group in ("usb_midi", "ble_midi", "usb_sysex", "ble_sysex"):
        ids = [item["id"] for item in document[group]]
        if len(ids) != len(set(ids)):
            raise ValueError(f"duplicate IDs in {group}")
        all_ids.extend(ids)
    if len(all_ids) != len(set(all_ids)):
        raise ValueError("encoder fixture IDs must be globally unique")

    for item in document["usb_midi"]:
        actual = [transport.encode_usb_event_packet(item["cable"], octets(item["message_hex"]))]
        expected = [octets(packet) for packet in item["packets_hex"]]
        if actual != expected:
            raise ValueError(f'{item["id"]}: USB encoder bytes differ: {actual!r}')

    for item in document["ble_midi"]:
        messages = [(entry["timestamp"], octets(entry["message_hex"]))
                    for entry in item["timestamped_messages"]]
        actual = transport.encode_ble_midi_packet(messages, item["att_mtu"])
        expected = octets(item["packet_hex"])
        if actual != expected:
            raise ValueError(f'{item["id"]}: BLE encoder bytes differ: {actual!r}')
        if len(actual) > min(512, item["att_mtu"] - 3):
            raise ValueError(f'{item["id"]}: GATT value exceeds ATT MTU payload limit')

    for item in document["usb_sysex"]:
        actual = transport.encode_usb_sysex_packets(item["cable"], octets(item["message_hex"]))
        expected = [octets(packet) for packet in item["packets_hex"]]
        if actual != expected:
            raise ValueError(f'{item["id"]}: USB SysEx encoder bytes differ: {actual!r}')

    for item in document["ble_sysex"]:
        actual = transport.encode_ble_midi_sysex_packets(
            octets(item["message_hex"]), item["start_timestamp"],
            item["end_timestamp"], item["att_mtu"])
        expected = [octets(packet) for packet in item["packets_hex"]]
        if actual != expected:
            raise ValueError(f'{item["id"]}: BLE SysEx encoder bytes differ: {actual!r}')
        if any(len(packet) > min(512, item["att_mtu"] - 3) for packet in actual):
            raise ValueError(f'{item["id"]}: GATT value exceeds ATT MTU payload limit')
    return len(all_ids)


def main():
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    count = validate_document(document)
    print(f"PASS: {count} encoder golden vectors match exact USB/BLE transport bytes; no physical transport was tested")


if __name__ == "__main__":
    main()
