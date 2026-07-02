-- One reconciliation execution (FO file vs BO file)
CREATE TABLE recon_runs (
    run_id       BIGSERIAL PRIMARY KEY,
    started_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at  TIMESTAMPTZ,
    status       TEXT NOT NULL DEFAULT 'RUNNING',
    fo_count     INTEGER NOT NULL DEFAULT 0,
    bo_count     INTEGER NOT NULL DEFAULT 0,
    matched      INTEGER NOT NULL DEFAULT 0,
    break_count  INTEGER NOT NULL DEFAULT 0
);

-- Front-office executed trades (staging, per run)
CREATE TABLE fo_trades (
    id              BIGSERIAL PRIMARY KEY,
    run_id          BIGINT NOT NULL REFERENCES recon_runs(run_id),
    trade_id        TEXT NOT NULL,
    trade_date      TEXT,
    settlement_date TEXT,
    ticker          TEXT,
    side            TEXT,
    quantity        NUMERIC,
    price           NUMERIC,
    account         TEXT,
    commission      NUMERIC,
    trade_status    TEXT
);

-- Post-trade / custodian file (staging, per run)
CREATE TABLE bo_trades (
    id              BIGSERIAL PRIMARY KEY,
    run_id          BIGINT NOT NULL REFERENCES recon_runs(run_id),
    trade_id        TEXT NOT NULL,
    trade_date      TEXT,
    settlement_date TEXT,
    ticker          TEXT,
    side            TEXT,
    quantity        NUMERIC,
    price           NUMERIC,
    account         TEXT,
    commission      NUMERIC,
    trade_status    TEXT
);

-- Detected reconciliation breaks / exceptions
CREATE TABLE breaks (
    break_id    BIGSERIAL PRIMARY KEY,
    run_id      BIGINT NOT NULL REFERENCES recon_runs(run_id),
    trade_id    TEXT NOT NULL,
    break_type  TEXT NOT NULL,           -- e.g. QTY_MISMATCH, MISSING_IN_BACKOFFICE
    severity    TEXT NOT NULL,           -- HIGH | MEDIUM | LOW
    field       TEXT,                    -- field in dispute (null for missing trades)
    fo_value    TEXT,
    bo_value    TEXT,
    status      TEXT NOT NULL DEFAULT 'OPEN',   -- OPEN | INVESTIGATING | RESOLVED | WAIVED
    assignee    TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Immutable audit trail for every break state change
CREATE TABLE break_events (
    event_id    BIGSERIAL PRIMARY KEY,
    break_id    BIGINT NOT NULL REFERENCES breaks(break_id),
    event_type  TEXT NOT NULL,           -- OPENED | ASSIGNED | COMMENT | STATUS_CHANGE
    actor       TEXT NOT NULL,
    note        TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_fo_run_trade ON fo_trades(run_id, trade_id);
CREATE INDEX idx_bo_run_trade ON bo_trades(run_id, trade_id);
CREATE INDEX idx_breaks_run   ON breaks(run_id);
CREATE INDEX idx_breaks_status ON breaks(status);
CREATE INDEX idx_events_break ON break_events(break_id);
