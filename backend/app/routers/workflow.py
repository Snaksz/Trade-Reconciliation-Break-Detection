from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..db import execute, fetch_one

router = APIRouter(prefix="/api/breaks", tags=["workflow"])

VALID_STATUS = {"OPEN", "INVESTIGATING", "RESOLVED", "WAIVED"}


class Assign(BaseModel):
    assignee: str
    actor: str = "analyst"


class Comment(BaseModel):
    note: str
    actor: str = "analyst"


class StatusChange(BaseModel):
    status: str
    note: str | None = None
    actor: str = "analyst"


def _require(break_id: int) -> dict:
    b = fetch_one("SELECT * FROM breaks WHERE break_id = :id", id=break_id)
    if not b:
        raise HTTPException(status_code=404, detail="break not found")
    return b


@router.post("/{break_id}/assign")
def assign(break_id: int, body: Assign):
    _require(break_id)
    execute(
        "UPDATE breaks SET assignee = :a, "
        "status = CASE WHEN status = 'OPEN' THEN 'INVESTIGATING' ELSE status END, "
        "updated_at = now() WHERE break_id = :id",
        a=body.assignee, id=break_id,
    )
    execute(
        "INSERT INTO break_events (break_id, event_type, actor, note) "
        "VALUES (:id, 'ASSIGNED', :actor, :note)",
        id=break_id, actor=body.actor, note=f"assigned to {body.assignee}",
    )
    return fetch_one("SELECT * FROM breaks WHERE break_id = :id", id=break_id)


@router.post("/{break_id}/comment")
def comment(break_id: int, body: Comment):
    _require(break_id)
    execute(
        "INSERT INTO break_events (break_id, event_type, actor, note) "
        "VALUES (:id, 'COMMENT', :actor, :note)",
        id=break_id, actor=body.actor, note=body.note,
    )
    return fetch_one("SELECT * FROM breaks WHERE break_id = :id", id=break_id)


@router.post("/{break_id}/status")
def change_status(break_id: int, body: StatusChange):
    _require(break_id)
    if body.status not in VALID_STATUS:
        raise HTTPException(status_code=400, detail=f"invalid status: {body.status}")
    execute(
        "UPDATE breaks SET status = :s, updated_at = now() WHERE break_id = :id",
        s=body.status, id=break_id,
    )
    execute(
        "INSERT INTO break_events (break_id, event_type, actor, note) "
        "VALUES (:id, 'STATUS_CHANGE', :actor, :note)",
        id=break_id, actor=body.actor, note=f"-> {body.status}: {body.note or ''}",
    )
    return fetch_one("SELECT * FROM breaks WHERE break_id = :id", id=break_id)
