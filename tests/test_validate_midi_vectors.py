"""Unit tests for logical MIDI fixture decoding and validation."""
import copy
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "validate_midi_vectors", ROOT / "scripts" / "validate_midi_vectors.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class DecodeMessageTests(unittest.TestCase):
    def test_note_on_velocity_zero_is_note_off(self):
        self.assertEqual(
            MODULE.decode_logical_message([0x90, 60, 0]),
            {"message": "note_off", "channel": 1, "note": 60,
             "source_encoding": "note_on_velocity_zero"},
        )

    def test_pitch_bend_14_bit_reconstruction(self):
        self.assertEqual(MODULE.decode_logical_message([0xE0, 0, 0])["value_14bit"], 0)
        self.assertEqual(MODULE.decode_logical_message([0xE0, 0, 64])["value_14bit"], 8192)
        self.assertEqual(MODULE.decode_logical_message([0xE0, 127, 127])["value_14bit"], 16383)

    def test_program_change_uses_two_bytes(self):
        self.assertEqual(
            MODULE.decode_logical_message([0xC0, 5]),
            {"message": "program_change", "channel": 1, "program": 5},
        )

    def test_channel_pressure_uses_two_bytes(self):
        self.assertEqual(
            MODULE.decode_logical_message([0xD0, 32]),
            {"message": "channel_pressure", "channel": 1, "pressure": 32},
        )

    def test_realtime_messages_are_single_byte(self):
        for status, name in MODULE.REALTIME_NAMES.items():
            with self.subTest(status=status):
                self.assertEqual(MODULE.decode_logical_message([status]), {"message": name})

    def test_rejects_data_byte_as_status(self):
        with self.assertRaises(ValueError):
            MODULE.decode_logical_message([0x40, 0, 0])

    def test_rejects_high_bit_in_channel_data(self):
        with self.assertRaises(ValueError):
            MODULE.decode_logical_message([0x90, 0x80, 1])

    def test_rejects_wrong_channel_message_length(self):
        with self.assertRaises(ValueError):
            MODULE.decode_logical_message([0xC0, 5, 6])

    def test_rejects_undefined_or_out_of_profile_system_status(self):
        for status in (0xF0, 0xF1, 0xF9, 0xFD, 0xFE, 0xFF):
            with self.subTest(status=status):
                with self.assertRaises(ValueError):
                    MODULE.decode_logical_message([status])


    def test_running_status_decodes_repeated_channel_messages(self):
        self.assertEqual(
            MODULE.decode_logical_stream(list(bytes.fromhex("90 3C 64 3E 5A"))),
            [
                {"message": "note_on", "channel": 1, "note": 60, "velocity": 100},
                {"message": "note_on", "channel": 1, "note": 62, "velocity": 90},
            ],
        )

    def test_realtime_can_interrupt_channel_message_data(self):
        self.assertEqual(
            MODULE.decode_logical_stream(list(bytes.fromhex("90 3C F8 64"))),
            [
                {"message": "timing_clock"},
                {"message": "note_on", "channel": 1, "note": 60, "velocity": 100},
            ],
        )

    def test_realtime_does_not_cancel_running_status(self):
        self.assertEqual(
            MODULE.decode_logical_stream(list(bytes.fromhex("B0 01 20 F8 07 40"))),
            [
                {"message": "control_change", "channel": 1, "controller": 1, "value": 32},
                {"message": "timing_clock"},
                {"message": "control_change", "channel": 1, "controller": 7, "value": 64},
            ],
        )

    def test_running_status_requires_initial_channel_status(self):
        with self.assertRaises(ValueError):
            MODULE.decode_logical_stream(list(bytes.fromhex("3C 64")))

    def test_system_common_status_cancels_running_status_and_is_rejected(self):
        with self.assertRaises(ValueError):
            MODULE.decode_logical_stream(list(bytes.fromhex("90 3C 64 F1")))

    def test_stream_rejects_incomplete_message(self):
        with self.assertRaises(ValueError):
            MODULE.decode_logical_stream(list(bytes.fromhex("90 3C")))

    def test_fixture_catalogue_matches_expected_decoding(self):
        document = json.loads(
            (ROOT / "test-vectors" / "midi-1.0-event-vectors.json").read_text(encoding="utf-8")
        )
        MODULE.validate_document(document)

    def test_fixture_validation_rejects_tampered_expected_value(self):
        document = json.loads(
            (ROOT / "test-vectors" / "midi-1.0-event-vectors.json").read_text(encoding="utf-8")
        )
        broken = copy.deepcopy(document)
        broken["vectors"][0]["expected"]["velocity"] = 99
        with self.assertRaises(AssertionError):
            MODULE.validate_document(broken)


if __name__ == "__main__":
    unittest.main()
