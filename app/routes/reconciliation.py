from uuid import UUID
from fastapi import APIRouter, HTTPException
from app.db import engine
from app.services.runs import create_run, read_summary, exceptions

router = APIRouter()

@router.post("/batches/{batch_id}/reconcile", status_code=201)
def reconcile(batch_id: str):
    with engine.begin() as conn:
        summary = create_run(conn, batch_id)
        if summary is None:
            raise HTTPException(404, "Unknown batch")
        return summary

@router.get("/runs/{run_id}")
def get_run(run_id: UUID):
    with engine.connect() as conn:
        summary = read_summary(conn, run_id)
        if summary is None:
            raise HTTPException(404, "Unknown run")
        return summary

@router.get("/runs/{run_id}/exceptions")
def get_exceptions(run_id: UUID):
    with engine.connect() as conn:
        if read_summary(conn, run_id) is None:
            raise HTTPException(404, "Unknown run")
        return exceptions(conn, run_id)
