import pytest
from sqlalchemy import text
from app.services.reconcile import compare_batch
from simulator.investigation import CLEAN
from simulator.scenarios import generate_case


@pytest.mark.parametrize("seed", range(20))
def test_synthetic_labels_match_reconciliation(conn, seed):
    expected, reported, label = generate_case(seed)
    assert (expected, reported, label) == generate_case(seed)
    assert expected != generate_case(seed + 4)[0]
    for table, rows in [("expected_transactions", expected), ("settlement_lines", reported)]:
        conn.execute(text(f"INSERT INTO {table} VALUES "
                          "(:batch_id,:transaction_ref,:booking_id,:amount_paise,:fee_paise)"),
                     list(rows.values()))
    result = compare_batch(conn, next(iter(expected.values()))["batch_id"])
    errors = [row for row in result["rows"] if row["reason"] != "matched"]
    assert len(errors) == int(label != CLEAN)
    assert ({key: errors[0][key] for key in CLEAN} if errors else CLEAN) == label
