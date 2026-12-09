"""Agent-facing service. An unguessable episode ID grants access to that episode."""
import json
import secrets
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StrictInt
from sqlalchemy import text

from app.db import engine
from simulator.investigation import Investigation
from simulator.scenarios import generate_case

app = FastAPI(title="Payment Investigation Environment")


class ListAction(BaseModel):
    type: Literal["list"]


class InspectAction(BaseModel):
    type: Literal["inspect"]
    transaction_ref: str


class Finding(BaseModel):
    transaction_ref: str | None
    reason: Literal["matched", "fee_mismatch", "amount_mismatch", "missing_settlement"]
    difference_paise: StrictInt


class SubmitAction(BaseModel):
    type: Literal["submit"]
    finding: Finding


class Step(BaseModel):
    index: int = Field(ge=0)
    action: Annotated[ListAction | InspectAction | SubmitAction, Field(discriminator="type")]


@app.post("/episodes", status_code=201)
def create():
    episode_id, seed = uuid4(), secrets.randbits(62)
    task = Investigation(generate_case).reset(seed)
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO investigation_episodes (id, seed) VALUES (:id, :seed)"),
                     {"id": episode_id, "seed": seed})
    return {"episode_id": episode_id, **task}


@app.post("/episodes/{episode_id}/steps")
def step(episode_id: UUID, body: Step):
    action = body.action.model_dump()
    with engine.begin() as conn:
        row = conn.execute(text("SELECT seed, trace FROM investigation_episodes "
                                "WHERE id=:id FOR UPDATE"), {"id": episode_id}).one_or_none()
        if row is None:
            raise HTTPException(404, "Unknown episode")
        trace = row.trace
        if body.index < len(trace) and trace[body.index]["action"] == action:
            return trace[body.index]
        if body.index != len(trace) or (trace and trace[-1]["done"]):
            raise HTTPException(409, "Step index conflict or episode closed")
        env = Investigation(generate_case)
        env.reset(row.seed)
        env.trace = trace
        try:
            env.step(action)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        conn.execute(text("UPDATE investigation_episodes SET trace=CAST(:trace AS jsonb) WHERE id=:id"),
                     {"trace": json.dumps(env.trace), "id": episode_id})
        return env.trace[-1]


@app.get("/episodes/{episode_id}/trace")
def replay(episode_id: UUID):
    with engine.connect() as conn:
        trace = conn.scalar(text("SELECT trace FROM investigation_episodes WHERE id=:id"),
                            {"id": episode_id})
    if trace is None:
        raise HTTPException(404, "Unknown episode")
    return trace
