from pathlib import Path
from sqlalchemy import text

QUERY = text((Path(__file__).resolve().parents[1] / "sql/reconcile_batch.sql").read_text())

def compare_batch(conn, batch_id):
    rows = [dict(row) for row in conn.execute(QUERY, {"batch_id": batch_id}).mappings()]
    totals = {}
    for field in ("expected_net_paise", "actual_net_paise", "difference_paise"):
        for row in rows:
            row[field] = int(row[field])
        totals[field] = sum(row[field] for row in rows)
    if totals["difference_paise"] != totals["actual_net_paise"] - totals["expected_net_paise"]:
        raise ValueError("Batch totals do not balance")
    return {"batch_id": batch_id, "currency": "INR", **totals, "rows": rows}
