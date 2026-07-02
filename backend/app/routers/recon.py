from fastapi import APIRouter

from ..config import settings
from ..data.generate import write_files
from ..db import engine, fetch_all, fetch_one
from ..recon.engine import run_reconciliation

router = APIRouter(prefix="/api/recon", tags=["recon"])


@router.post("/run")
def run(regenerate: bool = False):
    if regenerate:
        write_files(settings.data_dir)   # fresh random data
    run_id = run_reconciliation(engine, settings.data_dir)
    return fetch_one("SELECT * FROM recon_runs WHERE run_id = :r", r=run_id)


@router.get("/runs")
def list_runs():
    return fetch_all("SELECT * FROM recon_runs ORDER BY run_id DESC")


@router.get("/runs/{run_id}")
def get_run(run_id: int):
    return fetch_one("SELECT * FROM recon_runs WHERE run_id = :r", r=run_id)
