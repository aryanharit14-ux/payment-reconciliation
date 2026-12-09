"""Synthetic, single-fault settlement batches with separately generated labels."""
from random import Random
from simulator.investigation import CLEAN

KINDS = ("fee_mismatch", "missing_settlement", "amount_mismatch", "matched")


def generate_case(seed):
    rng = Random(seed)
    kind = KINDS[seed % len(KINDS)]
    refs = rng.sample(range(10000, 99999), rng.randint(4, 8))
    batch = f"B-{rng.randrange(10**9)}"
    expected = {}
    for number in refs:
        ref = f"TX-{number}"
        expected[ref] = dict(batch_id=batch, transaction_ref=ref,
                             booking_id=f"BK-{rng.randrange(10**6)}",
                             amount_paise=rng.randint(100, 2000) * 100,
                             fee_paise=rng.randint(1, 50) * 10)
    reported = {ref: row.copy() for ref, row in expected.items()}
    target = rng.choice(list(expected))
    delta = rng.randint(1, 80) * 10
    answer = CLEAN.copy()
    if kind == "fee_mismatch":
        reported[target]["fee_paise"] += delta
        delta = -delta
    elif kind == "amount_mismatch":
        reported[target]["amount_paise"] += delta
    elif kind == "missing_settlement":
        missing = reported.pop(target)
        delta = missing["fee_paise"] - missing["amount_paise"]
    if kind != "matched":
        answer = dict(transaction_ref=target, reason=kind, difference_paise=delta)
    rows = list(reported.items())
    rng.shuffle(rows)
    return expected, dict(rows), answer
