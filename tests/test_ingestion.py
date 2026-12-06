from uuid import uuid4
from fastapi.testclient import TestClient
from sqlalchemy import text
from app.db import engine
from app.main import app
from app.seed import FIXTURES

client = TestClient(app)

def test_event_replay_and_conflict():
    event = dict(event_id=uuid4().hex, booking_id="b", transaction_ref="p", amount_paise=100, event_type="payment")
    assert client.post("/events", json=event).json()["status"] == "accepted"
    assert client.post("/events", json=event).json()["status"] == "duplicate"
    assert client.post("/events", json={**event, "amount_paise": 101}).status_code == 409

def test_import_rollback_recovery_and_replay():
    batch = uuid4().hex
    content = (FIXTURES / "settlement_batch_001.csv").read_text().replace("batch_001", batch)
    def upload(csv):
        return client.post("/settlements/import", content=csv.encode(), headers={"Content-Type":"text/csv"})
    assert upload(content + f"{batch},B-bad,bad,garbage,0\n").status_code == 422
    with engine.connect() as conn:
        for table in ("settlement_lines", "settlement_imports"):
            assert conn.execute(text(f"SELECT count(*) FROM {table} WHERE batch_id=:b"), {"b":batch}).scalar() == 0
    assert upload(content).json()["rows"] == 4
    assert upload(content).json()["status"] == "duplicate"
    assert upload(content.replace("7000", "8000")).status_code == 409
