import csv
from typing import Annotated
from fastapi import APIRouter, Body, HTTPException
from app.db import engine
from app.services.import_settlement import import_settlement

router = APIRouter()

@router.post("/settlements/import")
def upload(content: Annotated[bytes, Body(media_type="text/csv")]):
    try:
        with engine.begin() as conn:
            return import_settlement(conn, content)
    except (ValueError, csv.Error) as exc:
        raise HTTPException(422, str(exc)) from exc
