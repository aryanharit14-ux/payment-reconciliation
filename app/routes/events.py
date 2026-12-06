from fastapi import APIRouter
from app.db import engine
from app.schemas import PaymentEvent
from app.services.ingest_events import ingest_event

router = APIRouter()

@router.post("/events")
def receive_event(event: PaymentEvent):
    with engine.begin() as conn:
        return {"event_id": event.event_id, "status": ingest_event(conn, event)}
