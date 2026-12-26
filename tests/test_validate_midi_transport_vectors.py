"""Unit tests for transport-specific MIDI fixture decoders."""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("validate_midi_transport_vectors", ROOT / "scripts" / "validate_midi_transport_vectors.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class UsbMidiTests(unittest.TestCase):
    def test_decodes_cable_and_note_on(self):
        self.assertEqual(MODULE.decode_usb_event_packet(list(bytes.fromhex("19 90 3C 64"))),
                         {"cable": 1, "event": {"message": "note_on", "channel": 1, "note": 60, "velocity": 100}})

    def test_rejects_non_four_byte_packet(self):
        with self.assertRaises(ValueError):
            MODULE.decode_usb_event_packet([0x19, 0x90, 0x3C])

    def test_rejects_cin_status_mismatch(self):
        with self.assertRaises(ValueError):
            MODULE.decode_usb_event_packet(list(bytes.fromhex("19 80 3C 40")))

    def test_rejects_nonzero_padding_for_two_byte_message(self):
        with self.assertRaises(ValueError):
            MODULE.decode_usb_event_packet(list(bytes.fromhex("1C C0 05 01")))

    def test_rejects_unsupported_sysex_cin(self):
        with self.assertRaises(ValueError):
            MODULE.decode_usb_event_packet(list(bytes.fromhex("14 F0 01 02")))


class BleMidiTests(unittest.TestCase):
    def test_decodes_header_timestamp_and_note(self):
        self.assertEqual(MODULE.decode_ble_midi_packet(list(bytes.fromhex("80 80 90 3C 64"))),
                         [{"timestamp_13bit_ms": 0, "event": {"message": "note_on", "channel": 1, "note": 60, "velocity": 100}}])

    def test_decodes_running_status_within_packet(self):
        result = MODULE.decode_ble_midi_packet(list(bytes.fromhex("84 84 90 3C 64 85 3E 5A")))
        self.assertEqual([x["event"]["note"] for x in result], [60, 62])
        self.assertEqual([x["timestamp_13bit_ms"] for x in result], [516, 517])

    def test_running_status_does_not_cross_packet_boundary(self):
        with self.assertRaises(ValueError):
            MODULE.decode_ble_midi_packet(list(bytes.fromhex("80 80 3C 64")))

    def test_rejects_reserved_header_bit(self):
        with self.assertRaises(ValueError):
            MODULE.decode_ble_midi_packet(list(bytes.fromhex("C0 80 90 3C 64")))

    def test_rejects_truncated_message(self):
        with self.assertRaises(ValueError):
            MODULE.decode_ble_midi_packet(list(bytes.fromhex("80 80 90 3C")))

    def test_rejects_timestamp_without_message(self):
        with self.assertRaises(ValueError):
            MODULE.decode_ble_midi_packet(list(bytes.fromhex("80 80")))

    def test_rejects_sysex_status_in_profile(self):
        with self.assertRaises(ValueError):
            MODULE.decode_ble_midi_packet(list(bytes.fromhex("80 80 F0")))

    def test_fixture_catalogue(self):
        import json
        doc = json.loads((ROOT / "test-vectors" / "midi-transport-vectors.json").read_text(encoding="utf-8"))
        MODULE.validate_document(doc)


class UsbMidiSysExTests(unittest.TestCase):
    def test_single_packet_sysex(self):
        packets = [list(bytes.fromhex("06 F0 F7 00"))]
        self.assertEqual(MODULE.decode_usb_event_packets(packets), [
            {"cable": 0, "event": {"message": "sysex", "data": [0xF0, 0xF7]}}
        ])

    def test_sysex_split_across_two_packets(self):
        packets = [list(bytes.fromhex("14 F0 01 02")), list(bytes.fromhex("16 03 F7 00"))]
        self.assertEqual(MODULE.decode_usb_event_packets(packets)[0]["event"]["data"],
                         [0xF0, 1, 2, 3, 0xF7])

    def test_sysex_split_across_three_packets(self):
        packets = [list(bytes.fromhex("04 F0 01 02")), list(bytes.fromhex("04 03 04 05")),
                   list(bytes.fromhex("07 06 07 F7"))]
        self.assertEqual(MODULE.decode_usb_event_packets(packets)[0]["event"]["data"],
                         [0xF0, 1, 2, 3, 4, 5, 6, 7, 0xF7])

    def test_realtime_is_allowed_during_sysex_and_order_is_preserved(self):
        packets = [list(bytes.fromhex("04 F0 01 02")), list(bytes.fromhex("0F F8 00 00")),
                   list(bytes.fromhex("06 03 F7 00"))]
        decoded = MODULE.decode_usb_event_packets(packets)
        self.assertEqual([x["event"]["message"] for x in decoded], ["sysex", "timing_clock"])
        self.assertEqual(decoded[0]["event"]["data"], [0xF0, 1, 2, 3, 0xF7])

    def test_sysex_isolated_by_cable(self):
        packets = [list(bytes.fromhex("14 F0 01 02")), list(bytes.fromhex("24 F0 03 04")),
                   list(bytes.fromhex("16 05 F7 00")), list(bytes.fromhex("26 06 F7 00"))]
        decoded = MODULE.decode_usb_event_packets(packets)
        self.assertEqual([x["cable"] for x in decoded], [1, 2])
        self.assertEqual(decoded[0]["event"]["data"], [0xF0, 1, 2, 5, 0xF7])
        self.assertEqual(decoded[1]["event"]["data"], [0xF0, 3, 4, 6, 0xF7])

    def test_rejects_unterminated_sysex(self):
        with self.assertRaises(ValueError):
            MODULE.decode_usb_event_packets([list(bytes.fromhex("04 F0 01 02"))])

    def test_rejects_termination_without_start(self):
        with self.assertRaises(ValueError):
            MODULE.decode_usb_event_packets([list(bytes.fromhex("06 01 F7 00"))])



class BleMidiSysExTests(unittest.TestCase):
    def test_single_packet_sysex(self):
        packets = [list(bytes.fromhex("80 80 F0 01 02 83 F7"))]
        self.assertEqual(MODULE.decode_ble_midi_sysex_packets(packets), [
            {"cable": 0, "event": {"message": "sysex", "data": [0xF0, 1, 2, 0xF7]}}
        ])

    def test_sysex_split_across_two_packets(self):
        packets = [list(bytes.fromhex("80 80 F0 01 02 03")), list(bytes.fromhex("80 04 05 86 F7"))]
        decoded = MODULE.decode_ble_midi_sysex_packets(packets)
        self.assertEqual(decoded[0]["event"]["data"], [0xF0, 1, 2, 3, 4, 5, 0xF7])

    def test_sysex_split_across_three_packets(self):
        packets = [list(bytes.fromhex("80 80 F0 01 02")), list(bytes.fromhex("80 03 04 05")),
                   list(bytes.fromhex("80 06 87 F7"))]
        decoded = MODULE.decode_ble_midi_sysex_packets(packets)
        self.assertEqual(decoded[0]["event"]["data"], [0xF0, 1, 2, 3, 4, 5, 6, 0xF7])

    def test_realtime_inside_sysex_requires_timestamp(self):
        packets = [list(bytes.fromhex("80 80 F0 01 02")),
                   list(bytes.fromhex("80 03 84 F8 05")),
                   list(bytes.fromhex("80 06 87 F7"))]
        decoded = MODULE.decode_ble_midi_sysex_packets(packets)
        self.assertEqual([x["event"]["message"] for x in decoded], ["sysex", "timing_clock"])
        self.assertEqual(decoded[1]["timestamp_13bit_ms"], 4)

    def test_rejects_continuation_without_start(self):
        with self.assertRaises(ValueError):
            MODULE.decode_ble_midi_sysex_packets([list(bytes.fromhex("80 01 02"))])

    def test_rejects_untimestamped_eox(self):
        with self.assertRaises(ValueError):
            MODULE.decode_ble_midi_sysex_packets([list(bytes.fromhex("80 80 F0 01 F7"))])

    def test_rejects_unterminated_sysex(self):
        with self.assertRaises(ValueError):
            MODULE.decode_ble_midi_sysex_packets([list(bytes.fromhex("80 80 F0 01 02"))])



class UsbMidiEncoderTests(unittest.TestCase):
    def test_round_trip_channel_voice(self):
        message = [0x90, 60, 100]
        packet = MODULE.encode_usb_event_packet(3, message)
        self.assertEqual(MODULE.decode_usb_event_packet(packet),
                         {"cable": 3, "event": {"message": "note_on", "channel": 1, "note": 60, "velocity": 100}})

    def test_round_trip_two_byte_message_padding(self):
        packet = MODULE.encode_usb_event_packet(0, [0xC0, 5])
        self.assertEqual(packet, list(bytes.fromhex("0C C0 05 00")))
        self.assertEqual(MODULE.decode_usb_event_packet(packet)["event"]["program"], 5)

    def test_rejects_invalid_cable_and_message_length(self):
        with self.assertRaises(ValueError):
            MODULE.encode_usb_event_packet(16, [0x90, 60, 100])
        with self.assertRaises(ValueError):
            MODULE.encode_usb_event_packet(0, [0x90, 60])


class BleMidiEncoderTests(unittest.TestCase):
    def test_round_trip_multiple_messages_and_timestamps(self):
        messages = [(516, [0x90, 60, 100]), (517, [0x90, 62, 90])]
        packet = MODULE.encode_ble_midi_packet(messages)
        decoded = MODULE.decode_ble_midi_packet(packet)
        self.assertEqual([x["timestamp_13bit_ms"] for x in decoded], [516, 517])
        self.assertEqual([x["event"]["note"] for x in decoded], [60, 62])

    def test_round_trip_realtime_interleaved_as_timestamped_event(self):
        packet = MODULE.encode_ble_midi_packet([(12, [0x90, 60, 100]), (13, [0xF8])])
        decoded = MODULE.decode_ble_midi_packet(packet)
        self.assertEqual([x["event"]["message"] for x in decoded], ["note_on", "timing_clock"])

    def test_timestamp_upper_boundary_round_trip(self):
        packet = MODULE.encode_ble_midi_packet([(0x1FFF, [0x80, 60, 64])])
        self.assertEqual(MODULE.decode_ble_midi_packet(packet)[0]["timestamp_13bit_ms"], 0x1FFF)

    def test_timestamp_low_rollover_is_encoded_and_decoded(self):
        packet = MODULE.encode_ble_midi_packet([(0x007F, [0x90, 60, 100]), (0x0080, [0x90, 61, 90])])
        self.assertEqual(MODULE.decode_ble_midi_packet(packet), [
            {"timestamp_13bit_ms": 0x007F, "event": {"message": "note_on", "channel": 1, "note": 60, "velocity": 100}},
            {"timestamp_13bit_ms": 0x0080, "event": {"message": "note_on", "channel": 1, "note": 61, "velocity": 90}}
        ])

    def test_timestamp_wraps_from_8191_to_zero(self):
        packet = MODULE.encode_ble_midi_packet([(0x1FFF, [0x90, 60, 100]), (0, [0x90, 61, 90])])
        decoded = MODULE.decode_ble_midi_packet(packet)
        self.assertEqual([x["timestamp_13bit_ms"] for x in decoded], [0x1FFF, 0])

    def test_running_status_without_timestamp_reuses_previous_timestamp(self):
        decoded = MODULE.decode_ble_midi_packet(list(bytes.fromhex("80 80 90 3C 64 3D 50")))
        self.assertEqual([x["timestamp_13bit_ms"] for x in decoded], [0, 0])
        self.assertEqual([x["event"]["note"] for x in decoded], [60, 61])

    def test_running_status_after_realtime_requires_timestamp(self):
        with self.assertRaises(ValueError):
            MODULE.decode_ble_midi_packet(list(bytes.fromhex("80 80 90 3C 64 81 F8 3D 50")))

    def test_rejects_second_timestamp_low_rollover(self):
        with self.assertRaises(ValueError):
            MODULE.decode_ble_midi_packet(list(bytes.fromhex("80 FF 90 3C 64 80 90 3D 50 FF 90 3E 50 80 90 3F 50")))

    def test_rejects_invalid_timestamp_and_empty_message_list(self):
        with self.assertRaises(ValueError):
            MODULE.encode_ble_midi_packet([])
        with self.assertRaises(ValueError):
            MODULE.encode_ble_midi_packet([(0x2000, [0x90, 60, 100])])


class TransportBoundaryRegressionTests(unittest.TestCase):
    def test_ble_gatt_payload_obeys_negotiated_att_mtu(self):
        packet = list(bytes.fromhex("80 80 90 3C 64"))
        self.assertTrue(MODULE.validate_ble_gatt_packet_size(packet, 23))
        with self.assertRaisesRegex(ValueError, "payload limit"):
            MODULE.validate_ble_gatt_packet_size([0] * 21, 23)
        with self.assertRaisesRegex(ValueError, "23..517"):
            MODULE.validate_ble_gatt_packet_size(packet, 22)
        self.assertTrue(MODULE.validate_ble_gatt_packet_size([0] * 512, 517))
        with self.assertRaisesRegex(ValueError, "payload limit"):
            MODULE.validate_ble_gatt_packet_size([0] * 513, 517)

    def test_ble_sysex_allows_multiple_realtime_interruptions_and_timestamp_rollover(self):
        packets = [list(bytes.fromhex("80 FF F0 01 80 F8 81 FA 02 82 FC 83 F7"))]
        decoded = MODULE.decode_ble_midi_sysex_packets(packets)
        self.assertEqual([item["event"]["message"] for item in decoded],
                         ["sysex", "timing_clock", "start", "stop"])
        self.assertEqual([item.get("timestamp_13bit_ms") for item in decoded[1:]],
                         [0x80, 0x81, 0x82])
        self.assertEqual(decoded[0]["event"]["data"], [0xF0, 0x01, 0x02, 0xF7])

    def test_usb_sysex_allows_interleaved_other_cable_and_preserves_cable_ownership(self):
        packets = [
            list(bytes.fromhex("14 F0 01 02")),
            list(bytes.fromhex("29 90 3C 64")),
            list(bytes.fromhex("24 F0 03 04")),
            list(bytes.fromhex("14 05 06 07")),
            list(bytes.fromhex("16 08 F7 00")),
            list(bytes.fromhex("26 08 F7 00")),
        ]
        decoded = MODULE.decode_usb_event_packets(packets)
        self.assertEqual([item["cable"] for item in decoded], [1, 2, 2])
        self.assertEqual(decoded[0]["event"]["data"], [0xF0, 1, 2, 5, 6, 7, 8, 0xF7])
        self.assertEqual(decoded[2]["event"]["data"], [0xF0, 3, 4, 8, 0xF7])
        self.assertEqual(decoded[1]["event"]["message"], "note_on")

    def test_usb_rejects_channel_status_mismatched_to_cin(self):
        malformed = [
            "08 90 3C 64",  # Note On status under Note Off CIN
            "0B 91 01 02",  # Control Change status with wrong channel nibble
            "0C C0 05 01",  # Non-zero padding for two-byte message
            "0F 90 3C 00",  # Channel status under single-byte CIN
        ]
        for packet in malformed:
            with self.subTest(packet=packet):
                with self.assertRaises(ValueError):
                    MODULE.decode_usb_event_packet(list(bytes.fromhex(packet)))

    def test_ble_sysex_rejects_disconnect_truncated_sequence_without_resume(self):
        with self.assertRaisesRegex(ValueError, "incomplete BLE-MIDI SysEx"):
            MODULE.decode_ble_midi_sysex_packets([
                list(bytes.fromhex("80 80 F0 01 02"))
            ])
        with self.assertRaises(ValueError):
            MODULE.decode_ble_midi_sysex_packets([
                list(bytes.fromhex("80 03 04 85 F7"))
            ])


if __name__ == "__main__":
    unittest.main()
