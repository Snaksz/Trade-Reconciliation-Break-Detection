# Trade Reconciliation & Break Detection

Compares front-office executed trades against post-trade (custodian / back-office)
files and automatically detects **breaks** — mismatches in quantity, price, ticker,
side, account, commission, settlement date, and trade status — plus trades missing
on either side. Breaks flow through an exception workflow with a full audit trail
and a reporting dashboard.

Built for a **Retail Flow Trader / trade-support** context: daily T+1 reconciliation,
break investigation, and exception management.

## Features

- Ingests two trade files (front office + back office) with Pandas
- Field-level break detection with per-field tolerances (price/commission)
- Detects missing trades on either side (unmatched `trade_id`)
- Severity classification (HIGH / MEDIUM / LOW)
- Exception workflow: assign → investigate → resolve / waive
- Immutable audit trail for every break state change
- Streamlit reporting dashboard (KPIs, charts, drill-down, workflow actions)
- One synthetic dataset regenerated on demand

## Tech Stack

Python, Pandas, PostgreSQL, SQLAlchemy, FastAPI, Streamlit, Docker.

## Architecture

```
Streamlit dashboard  --HTTP-->  FastAPI  -->  Pandas reconciliation engine
                                   |                      |
                                   v                      v
                               PostgreSQL  <----------  staging + breaks + audit
```

The API loads the two CSV files, the Pandas engine matches them on `trade_id`
and applies field rules, and results (staging trades, breaks, audit events) are
written to PostgreSQL. The Streamlit dashboard reads and drives everything over REST.

## Reconciliation Logic

1. **Match** front-office and back-office rows on `trade_id` (outer join).
2. **Unmatched** trades become `MISSING_IN_BACKOFFICE` / `MISSING_IN_FRONTOFFICE`.
3. **Matched** trades are compared field by field; each differing field emits one
   break. Numeric fields (price, commission) use a tolerance so tiny rounding
   differences are not flagged.

| Break type            | Field           | Severity | Rule            |
|-----------------------|-----------------|----------|-----------------|
| MISSING_IN_BACKOFFICE | (whole trade)   | HIGH     | no BO match     |
| MISSING_IN_FRONTOFFICE| (whole trade)   | HIGH     | no FO match     |
| TICKER_MISMATCH       | ticker          | HIGH     | exact           |
| SIDE_MISMATCH         | side            | HIGH     | exact           |
| ACCOUNT_MISMATCH      | account         | HIGH     | exact           |
| QTY_MISMATCH          | quantity        | HIGH     | exact numeric   |
| PRICE_MISMATCH        | price           | HIGH     | tolerance 0.01  |
| COMMISSION_MISMATCH   | commission      | LOW      | tolerance 0.01  |
| SETTLE_DATE_MISMATCH  | settlement_date | MEDIUM   | exact           |
| STATUS_MISMATCH       | trade_status    | MEDIUM   | exact           |

## Exception Workflow

Break status lifecycle: `OPEN → INVESTIGATING → RESOLVED | WAIVED`.

- **Assign** a break to an analyst (auto-moves OPEN → INVESTIGATING)
- **Comment** to record investigation notes
- **Status change** to resolve or waive with a note

## Audit Trail Design

Every break has an immutable `break_events` log. Rows are only ever inserted,
never updated or deleted, giving a complete, ordered history:

- `OPENED` — written automatically when the break is detected
- `ASSIGNED` — analyst assignment
- `COMMENT` — free-text investigation note
- `STATUS_CHANGE` — resolution / waive with reason

Each event records the actor, a note, and a timestamp, so any break can be
replayed end to end for compliance / supervision review.

## Getting Started

Requires Docker.

```bash
docker compose up --build
```

On first start the API generates the synthetic files, loads them, and runs one
reconciliation automatically. Then open:

- Dashboard: http://localhost:8501
- API docs (OpenAPI): http://localhost:8000/docs

Synthetic CSVs are written to `./data/` on the host.

## API Reference

```
POST /api/recon/run?regenerate=bool     Run reconciliation (optionally new data)
GET  /api/recon/runs                     List reconciliation runs
GET  /api/recon/runs/{id}                Run summary
GET  /api/breaks?run_id=&status=&severity=&break_type=   List / filter breaks
GET  /api/breaks/{id}                    Break + audit trail + both trade rows
POST /api/breaks/{id}/assign             Assign to an analyst
POST /api/breaks/{id}/comment            Add an investigation note
POST /api/breaks/{id}/status             Resolve / waive with a note
```

## Project Structure

```
trade-recon/
  backend/
    app/
      recon/     Pandas reconciliation engine + field rules
      data/      Synthetic trade-file generator
      routers/   recon / breaks / workflow endpoints
  dashboard/     Streamlit reporting + workflow UI
  db/
    01_schema.sql
  data/          Generated CSV files
  docker-compose.yml
```

## Resume Bullets

- Built an automated **T+1 trade reconciliation engine** in Python/Pandas that
  matches front-office executions against custodian post-trade files and detects
  breaks across quantity, price, ticker, side, account, commission, settlement
  date, and trade status, including trades missing on either side.
- Implemented **tolerance-based field matching** and a HIGH/MEDIUM/LOW severity
  model, cutting false positives on rounding differences while surfacing
  economically material breaks first.
- Designed a normalized **PostgreSQL** data model (staging trades, breaks, and an
  append-only audit trail) and exposed it through a **FastAPI** service powering
  an **exception-management workflow** (assign → investigate → resolve / waive).
- Delivered a **Streamlit reconciliation dashboard** with KPI tiles, break
  analytics by type/severity, drill-down into both trade records, and one-click
  workflow actions backed by a complete, replayable audit history.
- Containerized the full stack with **Docker Compose** and a synthetic
  data generator, making the reconciliation pipeline reproducible end to end.

## Roadmap

- [x] Field-level break detection with tolerances
- [x] Missing-trade detection on both sides
- [x] Exception workflow + audit trail
- [x] Streamlit reporting dashboard
- [ ] Configurable matching keys and tolerances per asset class
- [ ] Aging report (days a break has stayed open) + SLA breaches
- [ ] CSV/Excel export of open breaks for ops sign-off
- [ ] Auth + maker/checker approval on resolutions
