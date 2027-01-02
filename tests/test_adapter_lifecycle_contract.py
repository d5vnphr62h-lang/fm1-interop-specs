import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("adapter_lifecycle_contract", ROOT / "scripts" / "adapter_lifecycle_contract.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class AdapterLifecycleContractTests(unittest.TestCase):
    def test_all_synthetic_vectors_pass(self):
        import json
        doc = json.loads((ROOT / "test-vectors" / "adapter-lifecycle-vectors.json").read_text())
        self.assertEqual(MODULE.validate(doc), [])

    def test_note_off_uses_note_on_owner(self):
        case = {"operation":"note_pair","input":{"note_on":{"port":"A","channel":1,"note":64},"current_route":{"port":"B","channel":2}}}
        self.assertEqual(MODULE.evaluate(case), {"note_off":{"port":"A","channel":1,"note":64}})

    def test_multiple_candidates_are_not_guessed(self):
        case = {"operation":"select","input":{"candidates":["A","B"]}}
        self.assertEqual(MODULE.evaluate(case), {"selected":None,"reason":"ambiguous"})

    def test_source_disconnect_releases_only_that_source_and_resets_parser(self):
        case = {
            "operation": "disconnect_source",
            "input": {
                "source": "USB",
                "held_notes": [
                    {"source": "USB", "channel": 0, "note": 60},
                    {"source": "BLE", "channel": 0, "note": 60}
                ],
                "parser_states": [
                    {"source": "USB", "running_status": 144, "data_count": 1, "in_sysex": False},
                    {"source": "BLE", "running_status": 144, "data_count": 0, "in_sysex": False}
                ]
            }
        }
        actual = MODULE.evaluate(case)
        self.assertEqual(actual["released"], [{"source": "USB", "channel": 0, "note": 60}])
        self.assertEqual(actual["retained"], [{"source": "BLE", "channel": 0, "note": 60}])
        self.assertEqual(actual["parser_states"], [
            {"source": "USB", "running_status": None, "data_count": 0, "in_sysex": False},
            {"source": "BLE", "running_status": 144, "data_count": 0, "in_sysex": False}
        ])
        self.assertEqual(actual["runtime_release_event"], {
            "type": "ALL_NOTES_OFF", "source": "USB", "channel": "ALL"
        })

    def test_queue_overflow_converges_router_and_runtime_ownership(self):
        case = {
            "operation": "queue_overflow_resync",
            "input": {
                "capacity": 64, "queued": 64, "dropped_event": "NOTE_OFF",
                "router_held_notes": [{"source": "USB", "channel": 0, "note": 60}],
                "runtime_held_notes": [{"source": "USB", "channel": 0, "note": 60}]
            }
        }
        self.assertEqual(MODULE.evaluate(case), {
            "recovery": "GLOBAL_PANIC",
            "router_owners": [],
            "runtime_release_event": {"type": "ALL_NOTES_OFF", "source": "ALL", "channel": "ALL"},
            "runtime_owners": []
        })

    def test_disconnect_does_not_fail_over(self):
        case = {"operation":"disconnect_no_failover","input":{"selected":"A","disconnect":"A","other_connected":["B"]}}
        self.assertEqual(MODULE.evaluate(case), {"selected":None,"state":"detached_no_failover"})


if __name__ == "__main__":
    unittest.main()
