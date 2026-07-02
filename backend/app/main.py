from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from .config import settings
from .data.generate import ensure_data
from .db import engine, wait_for_db
from .recon.engine import run_reconciliation
from .routers import breaks, recon, workflow


@asynccontextmanager
async def lifespan(app: FastAPI):
    wait_for_db()
    ensure_data(settings.data_dir)                 # create synthetic files if missing
    with engine.begin() as c:
        runs = c.execute(text("SELECT count(*) FROM recon_runs")).scalar()
    if runs == 0:
        run_reconciliation(engine, settings.data_dir)   # seed one run for the dashboard
    yield


app = FastAPI(title="Trade Reconciliation & Break Detection", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(recon.router)
app.include_router(breaks.router)
app.include_router(workflow.router)


@app.get("/health")
def health():
    return {"status": "ok"}
