from collections import Counter
import unittest

from simulator.benchmark import EVAL_SEEDS, TRAIN_CASES, benchmark, replay
from simulator.scenarios import KINDS


class BenchmarkTest(unittest.TestCase):
    def test_held_out_comparison_and_replay(self):
        self.assertTrue(set(range(TRAIN_CASES)).isdisjoint(EVAL_SEEDS))
        trials = benchmark()
        for agent in ["rules", "learned"]:
            rows = [r for r in trials if r["agent"] == agent]
            self.assertEqual(Counter(r["kind"] for r in rows), {kind: 5 for kind in KINDS})
            self.assertEqual([r["seed"] for r in rows], list(EVAL_SEEDS))
            for row in rows:
                self.assertEqual(replay(row), row["trace"])
                self.assertLessEqual(row["steps"], 20)
        self.assertTrue(all(r["exact"] for r in trials if r["agent"] == "rules"))
