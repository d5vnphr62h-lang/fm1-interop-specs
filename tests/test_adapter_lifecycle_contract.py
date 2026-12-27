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

    def test_disconnect_does_not_fail_over(self):
        case = {"operation":"disconnect_no_failover","input":{"selected":"A","disconnect":"A","other_connected":["B"]}}
        self.assertEqual(MODULE.evaluate(case), {"selected":None,"state":"detached_no_failover"})


if __name__ == "__main__":
    unittest.main()
