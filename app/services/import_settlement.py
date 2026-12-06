import csv
import hashlib
import io
from sqlalchemy import text
from app.schemas import ImportConflict, SettlementLine

def import_settlement(conn, content):
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
    if sorted(reader.fieldnames or []) != sorted(SettlementLine.model_fields):
        raise ValueError("Expected settlement CSV column names")
    batch_id = None
    seen = set()
    checksum = hashlib.sha256(content).hexdigest()
    for raw in reader:
        row = SettlementLine.model_validate(raw)
        if batch_id is None:
            batch_id = row.batch_id
            params = {"batch": batch_id, "checksum": checksum}
            inserted = conn.execute(text("""
                INSERT INTO settlement_imports (batch_id, checksum) VALUES (:batch, :checksum)
                ON CONFLICT (batch_id) DO NOTHING RETURNING batch_id
            """), params).scalar_one_or_none()
            if inserted is None:
                previous = conn.execute(text("SELECT checksum FROM settlement_imports WHERE batch_id=:batch"), params).scalar_one()
                if previous == checksum:
                    return {"batch_id": batch_id, "status": "duplicate"}
                raise ImportConflict("Batch already imported with different contents")
        if row.batch_id != batch_id or row.transaction_ref in seen:
            raise ValueError("Each file must contain one batch and unique transaction references")
        seen.add(row.transaction_ref)
        inserted = conn.execute(text("""
            INSERT INTO settlement_lines (batch_id, transaction_ref, booking_id, amount_paise, fee_paise)
            VALUES (:batch_id,:transaction_ref,:booking_id,:amount_paise,:fee_paise)
            ON CONFLICT DO NOTHING RETURNING transaction_ref
        """), row.model_dump()).scalar_one_or_none()
        if inserted is None:
            existing = conn.execute(text("""
                SELECT * FROM settlement_lines WHERE batch_id=:batch_id AND transaction_ref=:transaction_ref
            """), row.model_dump()).mappings().one()
            if dict(existing) != row.model_dump():
                raise ImportConflict("Settlement line already exists with different contents")
    if not seen:
        raise ValueError("File contains no settlement lines")
    count = conn.execute(text("SELECT count(*) FROM settlement_lines WHERE batch_id=:batch"), {"batch": batch_id}).scalar_one()
    if count != len(seen):
        raise ImportConflict("Existing batch contains additional lines")
    return {"batch_id": batch_id, "status": "accepted", "rows": len(seen)}
