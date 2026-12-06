import json
from sqlalchemy import text
from app.seed import FIXTURES, seed
from app.services.reconcile import compare_batch

def test_reference_result(conn):
    seed()
    expected = json.loads((FIXTURES / "expected_results.json").read_text())
    result = compare_batch(conn, "batch_001")
    exceptions = [row for row in result["rows"] if row["reason"] != "matched"]
    for key in set(expected) - {"exceptions"}:
        assert result[key] == expected[key]
    assert len(exceptions) == 1
    for key, value in expected["exceptions"][0].items():
        assert exceptions[0][key] == value
    assert (exceptions[0]["expected_fee_paise"], exceptions[0]["actual_fee_paise"]) == (4000, 7000)

def test_missing_and_offsetting_differences(conn):
    conn.execute(text("""INSERT INTO expected_transactions VALUES
        ('edges','missing','B',200,0), ('edges','offset','C',100,2);
    """))
    conn.execute(text("""INSERT INTO settlement_lines VALUES
        ('edges','extra','D',350,0), ('edges','offset','C',110,12)"""))
    result = compare_batch(conn, "edges")
    assert {r["transaction_ref"]: r["reason"] for r in result["rows"]} == {
        "missing":"missing_settlement", "extra":"unexpected_settlement", "offset":"amount_mismatch"
    }
    assert result["difference_paise"] == 150
