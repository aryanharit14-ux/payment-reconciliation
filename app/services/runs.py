import json
from uuid import uuid4
from sqlalchemy import text
from app.services.reconcile import compare_batch

def create_run(conn, batch_id):
    result = compare_batch(conn, batch_id)
    rows = result.pop("rows")
    if not rows:
        return None
    summary = {**result, "run_id": str(uuid4()), "row_count": len(rows),
               "exception_count": sum(row["reason"] != "matched" for row in rows)}
    conn.execute(text("""
        INSERT INTO reconciliation_runs
            (run_id, batch_id, expected_net_paise, actual_net_paise, difference_paise, row_count, exception_count)
        VALUES (:run_id,:batch_id,:expected_net_paise,:actual_net_paise,:difference_paise,:row_count,:exception_count)
    """), summary)
    conn.execute(text("""
        INSERT INTO reconciliation_results VALUES (:id,:ref,:reason,CAST(:evidence AS jsonb))
    """), [{"id": summary["run_id"], "ref": row["transaction_ref"], "reason": row["reason"],
           "evidence": json.dumps(row)} for row in rows])
    return summary

def read_summary(conn, run_id):
    row = conn.execute(text("SELECT * FROM reconciliation_runs WHERE run_id=:id"), {"id":run_id}).mappings().one_or_none()
    if row is None:
        return None
    result = dict(row)
    for field in ("expected_net_paise", "actual_net_paise", "difference_paise"):
        result[field] = int(result[field])
    return {**result, "currency":"INR"}

def exceptions(conn, run_id):
    return list(conn.execute(text("""
        SELECT evidence FROM reconciliation_results
        WHERE run_id=:id AND reason <> 'matched' ORDER BY transaction_ref
    """), {"id":run_id}).scalars())
