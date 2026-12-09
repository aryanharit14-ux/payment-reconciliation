"""Train a small tabular policy from terminal rewards and evaluate it on fresh seeds."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from random import Random
from statistics import mean

from simulator.investigation import CLEAN, Investigation, baseline
from simulator.scenarios import KINDS, generate_case

TRAIN_CASES = 6000
EVAL_SEEDS = range(10000, 10020)


class LearnedPolicy:
    """List the references, then learn when to inspect another or submit a diagnosis."""
    def __init__(self):
        self.values = defaultdict(float)
        self.rng = Random(42)

    def run(self, act, training=False):
        refs = act({"type": "list"})["observation"]["transactions"]
        decisions = []
        for index, ref in enumerate(refs):
            evidence = act({"type": "inspect", "transaction_ref": ref})["observation"]
            left, right = evidence["expected"], evidence["reported"]
            amount = right["amount_paise"] if right else 0
            fee = right["fee_paise"] if right else 0
            state = (right is None, amount != left["amount_paise"], fee != left["fee_paise"],
                     index == len(refs) - 1)
            choices = KINDS if state[-1] else ("continue", *KINDS)
            if training and self.rng.random() < 0.25:
                choice = self.rng.choice(choices)
            else:
                choice = max(choices, key=lambda a: self.values.get((state, a), 0))
            decisions.append((state, choice))
            if choice == "continue":
                continue
            finding = CLEAN.copy() if choice == "matched" else dict(
                transaction_ref=ref, reason=choice,
                difference_paise=(amount - fee) - (left["amount_paise"] - left["fee_paise"]))
            result = act({"type": "submit", "finding": finding})
            if training:
                # Monte Carlo action values, with a discount for later reward.
                target = result["reward"]
                for decision in reversed(decisions):
                    self.values[decision] += 0.05 * (target - self.values[decision])
                    target *= 0.98
            return result


def train():
    policy = LearnedPolicy()
    env = Investigation(generate_case)
    for seed in range(TRAIN_CASES):
        env.reset(seed)
        policy.run(env.step, training=True)
    return policy


def benchmark():
    policy = train()
    trials = []
    for seed in EVAL_SEEDS:
        for name, agent in [("rules", baseline), ("learned", policy.run)]:
            env = Investigation(generate_case)
            env.reset(seed)
            result = agent(env.step)
            finding = env.trace[-1]["action"]["finding"]
            answer = env.answer
            trials.append(dict(agent=name, seed=seed, kind=answer["reason"], exact=result["reward"],
                               transaction_correct=finding["transaction_ref"] == answer["transaction_ref"],
                               cause_correct=finding["reason"] == answer["reason"],
                               amount_error_paise=abs(finding["difference_paise"] - answer["difference_paise"]),
                               steps=len(env.trace), trace=env.trace))
    return trials


def summarize(trials):
    print("agent    case                 exact   txn  cause   mean |error| (paise)   mean steps")
    for agent in ("rules", "learned"):
        for kind in (*KINDS, "all"):
            rows = [r for r in trials if r["agent"] == agent and (kind == "all" or r["kind"] == kind)]
            print(f"{agent:8} {kind:19} {sum(r['exact'] for r in rows):2}/{len(rows):<2} "
                  f"{sum(r['transaction_correct'] for r in rows):5} "
                  f"{sum(r['cause_correct'] for r in rows):6} "
                  f"{mean(r['amount_error_paise'] for r in rows):22.1f} "
                  f"{mean(r['steps'] for r in rows):12.1f}")


def replay(trial):
    env = Investigation(generate_case)
    env.reset(trial["seed"])
    for entry in trial["trace"]:
        result = env.step(entry["action"])
        if {"action": entry["action"], **result} != entry:
            raise ValueError("Replay diverged")
    if not env.done:
        raise ValueError("Incomplete episode")
    return env.trace


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, help="write or replay a JSON report")
    parser.add_argument("--replay", type=int, metavar="SEED")
    parser.add_argument("--agent", choices=["rules", "learned"], default="learned")
    args = parser.parse_args()
    if args.replay is None:
        trials = benchmark()
        summarize(trials)
        if args.report:
            args.report.write_text(json.dumps(trials, indent=2))
    else:
        if not args.report:
            parser.error("--replay requires --report")
        trials = json.loads(args.report.read_text())
        trial = next((r for r in trials if r["seed"] == args.replay and r["agent"] == args.agent), None)
        if trial is None:
            parser.error("Episode absent from report")
        print(json.dumps(replay(trial), indent=2))
