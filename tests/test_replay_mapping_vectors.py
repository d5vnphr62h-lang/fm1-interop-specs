import importlib.util
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "scripts" / "replay_mapping_vectors.py"
SPEC = importlib.util.spec_from_file_location("replay_mapping_vectors", PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

class MappingReplayTests(unittest.TestCase):
    def setUp(self):
        self.case = {
            "case_id":"MAP-TEST-001",
            "input":{"event":"CC","channel":1,"number":10,"value":64},
            "mapping":{"source":{"event":"CC","channel":1,"number":10},"action":"SET","target":"synthetic.x","transform":{"kind":"IDENTITY","parameters":{}}},
            "expected":{"action":"SET","target":"synthetic.x","value":64}
        }

    def test_identity_mapping(self):
        self.assertEqual(MODULE.replay(self.case), self.case["expected"])

    def test_source_mismatch_does_not_map(self):
        self.case["input"]["channel"] = 2
        self.assertIsNone(MODULE.replay(self.case))

    def test_scale_rounding_is_deterministic(self):
        self.case["mapping"]["transform"]={"kind":"SCALE","parameters":{"numerator":1,"denominator":2}}
        self.case["input"]["value"]=5
        self.assertEqual(MODULE.replay(self.case)["value"],3)

    def test_lookup_miss_does_not_emit_action(self):
        self.case["mapping"]["transform"]={"kind":"LOOKUP","parameters":{"table":{"1":9}}}
        self.assertIsNone(MODULE.replay(self.case))

    def test_zero_or_negative_denominator_rejected(self):
        self.case["mapping"]["transform"]={"kind":"SCALE","parameters":{"numerator":2,"denominator":0}}
        with self.assertRaises(ValueError):
            MODULE.replay(self.case)

    def test_duplicate_case_ids_rejected(self):
        self.assertTrue(any("unique" in e for e in MODULE.validate({"cases":[self.case,dict(self.case)]})))


    def test_duplicate_event_id_emits_only_once(self):
        mapping = {"source":{"event":"CC","channel":1,"number":10},"action":"SET","target":"synthetic.x","transform":{"kind":"IDENTITY","parameters":{}},"destination_origin":"HOST"}
        event = {"event":"CC","channel":1,"number":10,"value":64,"event_id":"evt-1","origin":"DEVICE"}
        self.assertEqual(len(MODULE.replay_batch([event,dict(event)], mapping)), 1)

    def test_return_echo_from_destination_is_suppressed(self):
        mapping = {"source":{"event":"CC","channel":1,"number":10},"action":"SET","target":"synthetic.x","transform":{"kind":"IDENTITY","parameters":{}},"destination_origin":"HOST"}
        event = {"event":"CC","channel":1,"number":10,"value":64,"event_id":"evt-2","origin":"HOST"}
        self.assertEqual(MODULE.replay_batch([event], mapping), [])

    def test_device_origin_event_is_forwarded_once(self):
        mapping = {"source":{"event":"CC","channel":1,"number":10},"action":"SET","target":"synthetic.x","transform":{"kind":"IDENTITY","parameters":{}},"destination_origin":"HOST"}
        event = {"event":"CC","channel":1,"number":10,"value":64,"event_id":"evt-3","origin":"DEVICE"}
        self.assertEqual(MODULE.replay_batch([event], mapping), [{"action":"SET","target":"synthetic.x","value":64}])

if __name__ == "__main__":
    unittest.main()
