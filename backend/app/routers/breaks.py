from fastapi import APIRouter, HTTPException

from ..db import fetch_all, fetch_one

router = APIRouter(prefix="/api/breaks", tags=["breaks"])


@router.get("")
def list_breaks(
    run_id: int | None = None,
    status: str | None = None,
    severity: str | None = None,
    break_type: str | None = None,
    limit: int = 1000,
):
    clauses, p = [], {}
    if run_id is not None:
        clauses.append("run_id = :run_id"); p["run_id"] = run_id
    if status:
        clauses.append("status = :status"); p["status"] = status
    if severity:
        clauses.append("severity = :severity"); p["severity"] = severity
    if break_type:
        clauses.append("break_type = :break_type"); p["break_type"] = break_type
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    p["lim"] = limit
    order = "ORDER BY CASE severity WHEN 'HIGH' THEN 0 WHEN 'MEDIUM' THEN 1 ELSE 2 END, break_id"
    return fetch_all(f"SELECT * FROM breaks {where} {order} LIMIT :lim", **p)


@router.get("/{break_id}")
def get_break(break_id: int):
    b = fetch_one("SELECT * FROM breaks WHERE break_id = :id", id=break_id)
    if not b:
        raise HTTPException(status_code=404, detail="break not found")
    events = fetch_all("SELECT * FROM break_events WHERE break_id = :id ORDER BY event_id", id=break_id)
    fo = fetch_one("SELECT * FROM fo_trades WHERE run_id = :r AND trade_id = :t",
                   r=b["run_id"], t=b["trade_id"])
    bo = fetch_one("SELECT * FROM bo_trades WHERE run_id = :r AND trade_id = :t",
                   r=b["run_id"], t=b["trade_id"])
    return {"break": b, "events": events, "fo_trade": fo, "bo_trade": bo}
