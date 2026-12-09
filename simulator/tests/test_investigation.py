import unittest
from simulator.investigation import Investigation, baseline


class InvestigationTest(unittest.TestCase):
    def test_reference_and_replay(self):
        env = Investigation()
        traces = []
        for _ in range(2):
            env.reset(7)
            self.assertEqual(baseline(env.step)["reward"], 1)
            traces.append(env.trace)
            self.assertEqual(env.trace[-1]["action"]["finding"], {
                "transaction_ref": "P-102", "reason": "fee_mismatch", "difference_paise": -3000})
            with self.assertRaises(ValueError):
                env.step({"type": "list"})
        self.assertEqual(*traces)

    def test_budget_and_incorrect_submission(self):
        env = Investigation(max_steps=1)
        env.reset()
        self.assertTrue(env.step({"type": "list"})["done"])
        env.reset()
        result = env.step({"type": "submit", "finding": {
            "transaction_ref": None, "reason": "matched", "difference_paise": 0}})
        self.assertEqual(result["reward"], 0)
