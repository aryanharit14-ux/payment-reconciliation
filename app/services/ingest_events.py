import json
from sqlalchemy import text
from app.schemas import ImportConflict

def ingest_event(conn, event):
    payload = event.model_dump()
    params = {"id": event.event_id, "data": json.dumps(payload)}
    inserted = conn.execute(text("""
        INSERT INTO provider_events VALUES (:id, CAST(:data AS jsonb), now())
        ON CONFLICT (event_id) DO NOTHING RETURNING event_id
    """), params).scalar_one_or_none()
    if inserted:
        return "accepted"
    previous = conn.execute(text("SELECT payload FROM provider_events WHERE event_id=:id"), params).scalar_one()
    if previous != payload:
        raise ImportConflict("Event ID already has different contents")
    return "duplicate"
