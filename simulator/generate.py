"""Prepare deterministic daily marketplace records and independent provider CSVs."""
import argparse
import csv
from datetime import date, timedelta
from pathlib import Path
from sqlalchemy import text
from app.db import engine
from app.seed import FIXTURES

def prepare(day, directory):
    batch = day.isoformat()
    with engine.begin() as conn, (FIXTURES / "marketplace_records.csv").open() as source:
        for row in csv.DictReader(source):
            row["batch_id"] = batch
            conn.execute(text("""
                INSERT INTO expected_transactions (batch_id, booking_id, transaction_ref, amount_paise, fee_paise)
                VALUES (:batch_id,:booking_id,:transaction_ref,:amount_paise,:fee_paise)
                ON CONFLICT DO NOTHING
            """), row)
    target = directory / f"{batch}.csv"
    content = (FIXTURES / "settlement_batch_001.csv").read_text().replace("batch_001", batch)
    if target.exists() and target.read_text() != content:
        raise ValueError(f"Refusing to replace different input: {target}")
    target.write_text(content)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--directory", type=Path, default=Path("/data/inbox"))
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    for offset in range(args.days):
        prepare(args.start + timedelta(days=offset), args.directory)
