import os

import pandas as pd
from sqlalchemy import text

from .rules import FIELDS, compare


def _missing(run_id, trade_id, btype) -> dict:
    return {
        "run_id": run_id, "trade_id": trade_id, "break_type": btype,
        "severity": "HIGH", "field": None, "fo_value": None,
        "bo_value": None, "status": "OPEN",
    }


def run_reconciliation(engine, data_dir: str) -> int:
    fo = pd.read_csv(os.path.join(data_dir, "frontoffice_trades.csv"))
    bo = pd.read_csv(os.path.join(data_dir, "backoffice_trades.csv"))

    with engine.begin() as c:
        run_id = c.execute(
            text("INSERT INTO recon_runs (status) VALUES ('RUNNING') RETURNING run_id")
        ).scalar()

    # persist both files as staging data for this run
    fo.assign(run_id=run_id).to_sql("fo_trades", engine, if_exists="append", index=False)
    bo.assign(run_id=run_id).to_sql("bo_trades", engine, if_exists="append", index=False)

    merged = fo.merge(bo, on="trade_id", how="outer", suffixes=("_fo", "_bo"), indicator=True)

    breaks, matched = [], 0
    for _, r in merged.iterrows():
        if r["_merge"] == "left_only":
            breaks.append(_missing(run_id, r["trade_id"], "MISSING_IN_BACKOFFICE"))
        elif r["_merge"] == "right_only":
            breaks.append(_missing(run_id, r["trade_id"], "MISSING_IN_FRONTOFFICE"))
        else:
            matched += 1
            fo_row = {f: r[f + "_fo"] for f in FIELDS}
            bo_row = {f: r[f + "_bo"] for f in FIELDS}
            for br in compare(fo_row, bo_row):
                br.update({"run_id": run_id, "trade_id": r["trade_id"], "status": "OPEN"})
                breaks.append(br)

    if breaks:
        cols = ["run_id", "trade_id", "break_type", "severity",
                "field", "fo_value", "bo_value", "status"]
        pd.DataFrame(breaks)[cols].to_sql("breaks", engine, if_exists="append", index=False)

    with engine.begin() as c:
        # open an audit event for every break detected in this run
        c.execute(text(
            "INSERT INTO break_events (break_id, event_type, actor, note) "
            "SELECT break_id, 'OPENED', 'system', 'auto-detected by reconciliation' "
            "FROM breaks WHERE run_id = :r"
        ), {"r": run_id})
        c.execute(text(
            "UPDATE recon_runs SET status='DONE', fo_count=:fo, bo_count=:bo, "
            "matched=:m, break_count=:bc, finished_at=now() WHERE run_id=:r"
        ), {"fo": int(len(fo)), "bo": int(len(bo)), "m": int(matched),
            "bc": int(len(breaks)), "r": run_id})

    return run_id
