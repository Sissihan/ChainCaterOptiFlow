# ChainCater OptiFlow System Architecture

## 1. Overview

```
Browser (React + Ant Design)
    │  Dashboard | Order Recommendation | Alerts | Reports
    ▼ HTTP/JSON
Flask REST API
    │ upload_data | run_model | generate_report | dashboard
    ▼
model.py (algorithm) + SQLAlchemy (persistence) + ReportLab (PDF)
    ▼
SQLite / PostgreSQL
```

## 2. Technology Stack

| Layer | Stack |
|-------|-------|
| Frontend | React 18, Ant Design 5, Axios |
| Backend | Flask 3, Flask-CORS, Flask-SQLAlchemy |
| Analytics | Pandas, NumPy |
| Reports | ReportLab |
| Database | SQLite (default), PostgreSQL (production) |

## 3. Core APIs

- **POST `/api/upload_data`** — CSV upload, cleanse, persist sales records
- **POST `/api/run_model`** — Run reorder optimization with constraints
- **POST `/api/generate_report`** — Export PDF analysis report

See Chinese architecture doc for full request/response schemas.

## 4. Algorithm Pipeline

Sales data → clean → forecast → `calculate_optimal_order_qty()` considering in-transit stock, lead time, safety stock, shelf-life and warehouse caps → alerts.

## 5. Data Model

`RawMaterial` 1—N `OrderRecord`, `RawMaterial` 1—N `SalesRecord`.

## 6. Deployment

Dev: React `:3000`, Flask `:5000`.  
Prod: Nginx → Gunicorn + static React build.

## 7. Security & Extension

Environment-based secrets; JWT auth planned for v1.1.

## 8. Repository Layout

`backend/` (API + algorithm), `frontend/` (UI), `docs/` (documentation).
