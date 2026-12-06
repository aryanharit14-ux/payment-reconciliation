"""Load the INR demo fixtures transactionally; never overwrite existing records."""
import csv
from pathlib import Path
from sqlalchemy import text
from app.db import engine

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
SOURCES = {"expected_transactions": "marketplace_records.csv", "settlement_lines": "settlement_batch_001.csv"}

def seed():
    with engine.begin() as conn:
        for table, filename in SOURCES.items():
            with (FIXTURES / filename).open() as source:
                for row in csv.DictReader(source):
                    conn.execute(text(f"""
                        INSERT INTO {table} (batch_id, transaction_ref, booking_id, amount_paise, fee_paise)
                        VALUES (:batch_id, :transaction_ref, :booking_id, :amount_paise, :fee_paise)
                        ON CONFLICT (batch_id, transaction_ref) DO NOTHING
                    """), row)

if __name__ == "__main__":
    seed()
