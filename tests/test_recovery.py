from uuid import uuid4
from fastapi.testclient import TestClient
from sqlalchemy import text
from app.main import app
from app.db import engine
from app.seed import seed

client = TestClient(app)

def test_investigation_api():
    seed()
    assert client.get("/docs").status_code == 200
    response = client.post("/batches/batch_001/reconcile")
    assert response.status_code == 201
    path = "/runs/" + response.json()["run_id"]
    summary = client.get(path).json()
    assert (summary["expected_net_paise"], summary["actual_net_paise"], summary["exception_count"]) == (271000, 268000, 1)
    exception, = client.get(path + "/exceptions").json()
    assert (exception["transaction_ref"], exception["booking_id"], exception["expected_fee_paise"], exception["actual_fee_paise"]) == ("P-102", "B-102", 4000, 7000)

def test_history_survives_late_records():
    batch = uuid4().hex
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO expected_transactions VALUES (:b,'P','B',700,0)"), {"b": batch})
    first = client.post(f"/batches/{batch}/reconcile").json()["run_id"]
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO settlement_lines VALUES (:b,'P','B',700,0)"), {"b": batch})
    second = client.post(f"/batches/{batch}/reconcile").json()["run_id"]
    assert first != second
    assert client.get(f"/runs/{first}/exceptions").json()[0]["reason"] == "missing_settlement"
    assert client.get(f"/runs/{second}/exceptions").json() == []

def test_unknown_batch_and_run():
    assert client.post("/batches/unknown-batch/reconcile").status_code == 404
    assert client.get(f"/runs/{uuid4()}/exceptions").status_code == 404
