"""Check two or more complete runs per day and all totals against the independent fixture."""
from datetime import date, timedelta
import sys
from sqlalchemy import text
from app.db import engine

def verify(start, days, minimum_runs):
    with engine.connect() as conn:
        for offset in range(days):
            batch = (start + timedelta(days=offset)).isoformat()
            params = {"batch": batch}
            totals = conn.execute(text("""
                SELECT expected_net_paise, actual_net_paise, difference_paise, exception_count
                FROM reconciliation_runs WHERE batch_id=:batch
            """), params).all()
            assert len(totals) >= minimum_runs, (batch, len(totals))
            assert set(totals) == {(271000, 268000, -3000, 1)}, (batch, totals)
            for table in ("expected_transactions", "settlement_lines"):
                count = conn.execute(text(f"SELECT count(*) FROM {table} WHERE batch_id=:batch"), params).scalar_one()
                assert count == 4, (batch, table, count)
    print(f"Verified {days} dates, at least {minimum_runs} runs per date; every batch differs by -3000 paise.")

if __name__ == "__main__":
    verify(date.fromisoformat(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]))
