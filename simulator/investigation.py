"""A bounded investigation with read-only evidence and a terminal reward."""
import csv
import json
from copy import deepcopy
from pathlib import Path

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
CLEAN = {"transaction_ref": None, "reason": "matched", "difference_paise": 0}


def reference_case(seed):
    def read_rows(filename):
        with (FIXTURES / filename).open() as source:
            rows = {}
            for row in csv.DictReader(source):
                for field in ("amount_paise", "fee_paise"):
                    row[field] = int(row[field])
                rows[row["transaction_ref"]] = row
            return rows

    answer = json.loads((FIXTURES / "expected_results.json").read_text())["exceptions"][0]
    return (read_rows("marketplace_records.csv"), read_rows("settlement_batch_001.csv"),
            {key: answer[key] for key in CLEAN})


class Investigation:
    def __init__(self, case_factory=reference_case, max_steps=20):
        if max_steps < 1:
            raise ValueError("max_steps must be positive")
        self.case_factory = case_factory
        self.max_steps = max_steps
        self.done = True

    def reset(self, seed=0):
        self.expected, self.reported, self.answer = self.case_factory(seed)
        self.done = False
        self.trace = []
        return {"task": "Identify the incorrect or missing settlement, or report matched.",
                "difference_convention": "reported net minus expected net, in paise",
                "max_steps": self.max_steps}

    def step(self, action):
        if self.done:
            raise ValueError("Episode is closed")
        kind = action.get("type")
        reward = 0
        if kind == "list":
            observation = {"transactions": sorted(self.expected.keys() | self.reported.keys())}
        elif kind == "inspect":
            ref = action.get("transaction_ref")
            if ref not in self.expected and ref not in self.reported:
                raise ValueError("Unknown transaction")
            observation = {"expected": self.expected.get(ref), "reported": self.reported.get(ref)}
        elif kind == "submit":
            finding = action.get("finding")
            if not isinstance(finding, dict) or set(finding) != set(CLEAN) or type(finding["difference_paise"]) is not int:
                raise ValueError("Submit a transaction_ref, reason and integer difference_paise")
            reward = int(finding == self.answer)
            observation = {"status": "submitted"}
            self.done = True
        else:
            raise ValueError("Unknown action")
        if len(self.trace) + 1 >= self.max_steps:
            self.done = True
        result = {"observation": deepcopy(observation), "reward": reward, "done": self.done}
        self.trace.append(deepcopy({"action": action, **result}))
        return result


def baseline(act):
    refs = act({"type": "list"})["observation"]["transactions"]
    for ref in refs:
        pair = act({"type": "inspect", "transaction_ref": ref})["observation"]
        left, right = pair["expected"], pair["reported"]
        if left == right:
            continue
        if right is None:
            reason = "missing_settlement"
        elif left["amount_paise"] != right["amount_paise"]:
            reason = "amount_mismatch"
        else:
            reason = "fee_mismatch"
        def net(row):
            return row["amount_paise"] - row["fee_paise"] if row else 0
        finding = dict(transaction_ref=ref, reason=reason, difference_paise=net(right)-net(left))
        break
    else:
        finding = CLEAN.copy()
    return act({"type": "submit", "finding": finding})


if __name__ == "__main__":
    env = Investigation()
    env.reset()
    baseline(env.step)
    print(json.dumps(env.trace, indent=2))
