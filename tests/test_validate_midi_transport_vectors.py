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

    def test_event_packet_enforces_negotiated_att_mtu_without_fragmenting(self):
        four_messages = [
            (1, [0x90, 60, 100]),
            (2, [0x90, 61, 100]),
            (3, [0x90, 62, 100]),
            (4, [0x90, 63, 100]),
        ]
        packet = MODULE.encode_ble_midi_packet(four_messages, att_mtu=23)
        self.assertEqual(len(packet), 17)
        self.assertTrue(MODULE.validate_ble_gatt_packet_size(packet, 23))

        # A fifth complete message would exceed the 20-byte ATT payload.
        with self.assertRaisesRegex(ValueError, "payload limit"):
            MODULE.encode_ble_midi_packet(
                four_messages + [(5, [0x90, 64, 100])], att_mtu=23
            )

        # Exact 512-byte characteristic-value boundary at ATT MTU 517:
        # 127 three-byte channel messages plus one two-byte Program Change.
        max_payload_messages = (
            [(i, [0x90, 60, 100]) for i in range(127)]
            + [(127, [0xC0, 1])]
        )
        max_packet = MODULE.encode_ble_midi_packet(max_payload_messages, att_mtu=517)
        self.assertEqual(len(max_packet), 512)
        self.assertTrue(MODULE.validate_ble_gatt_packet_size(max_packet, 517))

        # Channel/System events must not be fragmented across GATT packets.
        with self.assertRaisesRegex(ValueError, "payload limit"):
            MODULE.encode_ble_midi_packet(
                [(i, [0x90, 60, 100]) for i in range(128)], att_mtu=517
            )

    def test_event_encoder_rejects_invalid_att_mtu(self):
        with self.assertRaisesRegex(ValueError, "23..517"):
            MODULE.encode_ble_midi_packet([(0, [0x90, 60, 100])], att_mtu=22)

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


class EncoderGoldenVectorTests(unittest.TestCase):
    """Independent byte-level expectations; do not derive expected bytes from the decoder."""

    def test_usb_all_supported_channel_voice_cins_have_exact_packet_bytes(self):
        cases = [
            (0, [0x80, 60, 64], "08 80 3C 40"),
            (1, [0x90, 60, 100], "19 90 3C 64"),
            (2, [0xB2, 7, 100], "2B B2 07 64"),
            (3, [0xC3, 5], "3C C3 05 00"),
            (4, [0xD4, 70], "4D D4 46 00"),
            (5, [0xE5, 0, 64], "5E E5 00 40"),
        ]
        for cable, message, expected_hex in cases:
            with self.subTest(cable=cable, message=message):
                self.assertEqual(MODULE.encode_usb_event_packet(cable, message),
                                 list(bytes.fromhex(expected_hex)))

    def test_usb_realtime_golden_bytes(self):
        for status, expected in [(0xF8, "0F F8 00 00"),
                                 (0xFA, "0F FA 00 00"),
                                 (0xFB, "0F FB 00 00"),
                                 (0xFC, "0F FC 00 00")]:
            with self.subTest(status=status):
                self.assertEqual(MODULE.encode_usb_event_packet(0, [status]),
                                 list(bytes.fromhex(expected)))

    def test_ble_packet_golden_bytes_with_multiple_realtime_messages(self):
        messages = [(0x0123, [0x90, 60, 100]),
                    (0x0124, [0xF8]),
                    (0x0125, [0xFA])]
        self.assertEqual(MODULE.encode_ble_midi_packet(messages),
                         list(bytes.fromhex("82 A3 90 3C 64 A4 F8 A5 FA")))

    def test_ble_packet_golden_bytes_for_full_13bit_wrap(self):
        messages = [(0x1FFF, [0x90, 60, 100]),
                    (0x0000, [0x80, 60, 0])]
        self.assertEqual(MODULE.encode_ble_midi_packet(messages),
                         list(bytes.fromhex("BF FF 90 3C 64 80 80 3C 00")))

    def test_usb_encoder_rejects_non_7bit_data_and_unsupported_status(self):
        invalid = [
            (0, [0x90, 0x80, 1]),
            (0, [0x90, 60, 0x100]),
            (0, [0xF1]),
            (0, [0xF8, 0]),
        ]
        for cable, message in invalid:
            with self.subTest(message=message):
                with self.assertRaises(ValueError):
                    MODULE.encode_usb_event_packet(cable, message)

    def test_ble_encoder_rejects_non_7bit_data_and_unsupported_status(self):
        invalid = [
            [(0, [0x90, 0x80, 1])],
            [(0, [0xF1])],
            [(0, [0xF8, 0])],
        ]
        for messages in invalid:
            with self.subTest(messages=messages):
                with self.assertRaises(ValueError):
                    MODULE.encode_ble_midi_packet(messages)

    def test_ble_encoder_rejects_non_monotonic_or_ambiguous_timestamp_order(self):
        with self.assertRaises(ValueError):
            MODULE.encode_ble_midi_packet([
                (100, [0x90, 60, 100]),
                (99, [0x90, 61, 100]),
            ])

    def test_ble_encoder_rejects_timestamp_high_jump_not_representable_in_one_packet(self):
        # The packet header carries only the first timestampHigh. A later
        # timestampLow rollover can imply exactly one increment, not a jump
        # across multiple timestampHigh values.
        with self.assertRaisesRegex(ValueError, "timestampHigh cannot be represented"):
            MODULE.encode_ble_midi_packet([
                (1000, [0x90, 60, 100]),
                (5000, [0x90, 61, 100]),
            ])


class SysExEncoderGoldenVectorTests(unittest.TestCase):
    def test_usb_sysex_single_packet_golden_bytes(self):
        packets = MODULE.encode_usb_sysex_packets(0, [0xF0, 0x01, 0xF7])
        self.assertEqual(packets, [list(bytes.fromhex("07 F0 01 F7"))])
        self.assertEqual(MODULE.decode_usb_event_packets(packets)[0]["event"]["data"],
                         [0xF0, 0x01, 0xF7])

    def test_usb_sysex_mult_packet_golden_bytes(self):
        message = [0xF0, 1, 2, 3, 4, 5, 6, 7, 0xF7]
        packets = MODULE.encode_usb_sysex_packets(0, message)
        self.assertEqual(packets, [
            list(bytes.fromhex("04 F0 01 02")),
            list(bytes.fromhex("04 03 04 05")),
            list(bytes.fromhex("07 06 07 F7")),
        ])
        self.assertEqual(MODULE.decode_usb_event_packets(packets)[0]["event"]["data"], message)

    def test_usb_sysex_rejects_bad_envelope_and_data(self):
        for message in ([1, 2, 0xF7], [0xF0, 0x80, 0xF7], [0xF0, 1]):
            with self.subTest(message=message):
                with self.assertRaises(ValueError):
                    MODULE.encode_usb_sysex_packets(0, message)
        with self.assertRaises(ValueError):
            MODULE.encode_usb_sysex_packets(16, [0xF0, 0xF7])

    def test_ble_sysex_single_packet_golden_bytes(self):
        packets = MODULE.encode_ble_midi_sysex_packets(
            [0xF0, 1, 2, 0xF7], start_timestamp=0x0123, end_timestamp=0x0124)
        self.assertEqual(packets, [list(bytes.fromhex("82 A3 F0 01 02 A4 F7"))])
        self.assertEqual(MODULE.decode_ble_midi_sysex_packets(packets)[0]["event"]["data"],
                         [0xF0, 1, 2, 0xF7])

    def test_ble_sysex_fragmentation_obeys_att_payload_and_round_trips(self):
        message = [0xF0, *range(1, 41), 0xF7]
        packets = MODULE.encode_ble_midi_sysex_packets(
            message, start_timestamp=100, end_timestamp=101, att_mtu=23)
        self.assertGreater(len(packets), 1)
        self.assertTrue(all(len(packet) <= 20 for packet in packets))
        self.assertEqual(MODULE.decode_ble_midi_sysex_packets(packets)[0]["event"]["data"],
                         message)

    def test_ble_sysex_full_timestamp_wrap_and_mtu_validation(self):
        packets = MODULE.encode_ble_midi_sysex_packets(
            [0xF0, 1, 0xF7], start_timestamp=0x1FFF, end_timestamp=0)
        decoded = MODULE.decode_ble_midi_sysex_packets(packets)
        self.assertEqual(decoded[0]["event"]["data"], [0xF0, 1, 0xF7])
        with self.assertRaises(ValueError):
            MODULE.encode_ble_midi_sysex_packets(
                [0xF0, 0xF7], start_timestamp=0, att_mtu=22)
        with self.assertRaises(ValueError):
            MODULE.encode_ble_midi_sysex_packets(
                [0xF0, 0xF7], start_timestamp=0, end_timestamp=0x1000)

    def test_ble_sysex_rejects_bad_envelope_and_data(self):
        for message in ([1, 0xF7], [0xF0, 0x80, 0xF7], [0xF0, 1]):
            with self.subTest(message=message):
                with self.assertRaises(ValueError):
                    MODULE.encode_ble_midi_sysex_packets(message, start_timestamp=0)

    def test_ble_sysex_mtu_23_fragmentation_boundaries(self):
        # ATT MTU 23 permits a 20-byte GATT value. Exercise the exact
        # single-packet/fragmentation boundary and continuation/final capacities.
        for interior_length in (0, 1, 15, 16, 17, 18, 34, 35, 36, 54, 55):
            message = [0xF0, *([0x01] * interior_length), 0xF7]
            with self.subTest(interior_length=interior_length):
                packets = MODULE.encode_ble_midi_sysex_packets(
                    message, start_timestamp=127, end_timestamp=128, att_mtu=23)
                self.assertTrue(all(len(packet) <= 20 for packet in packets))
                self.assertEqual(
                    MODULE.decode_ble_midi_sysex_packets(packets)[0]["event"]["data"],
                    message)

    def test_ble_sysex_max_att_mtu_boundary_and_timestamp_wrap(self):
        # Maximum ATT MTU is capped at a 512-byte characteristic value.
        for interior_length in (507, 508, 509, 1018, 1020):
            message = [0xF0, *([0x02] * interior_length), 0xF7]
            with self.subTest(interior_length=interior_length):
                packets = MODULE.encode_ble_midi_sysex_packets(
                    message, start_timestamp=0x1FFF, end_timestamp=0, att_mtu=517)
                self.assertTrue(all(len(packet) <= 512 for packet in packets))
                self.assertEqual(
                    MODULE.decode_ble_midi_sysex_packets(packets)[0]["event"]["data"],
                    message)

    def test_usb_sysex_packet_length_boundaries_round_trip(self):
        for interior_length in range(0, 10):
            message = [0xF0, *([0x03] * interior_length), 0xF7]
            with self.subTest(interior_length=interior_length):
                packets = MODULE.encode_usb_sysex_packets(15, message)
                self.assertTrue(all(len(packet) == 4 for packet in packets))
                decoded = MODULE.decode_usb_event_packets(packets)
                self.assertEqual(decoded[0]["cable"], 15)
                self.assertEqual(decoded[0]["event"]["data"], message)

