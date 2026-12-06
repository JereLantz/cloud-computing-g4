# Architecture

## Overview

```
 User device                    Proxmox (3 LXC containers)
┌────────────────────┐ HTTPS ┌──────────────────────┐ HTTP  ┌──────────────────────┐  SQL  ┌──────────────────────┐
│ Android client     │──────▶│ LXC 1  Nginx         │──────▶│ LXC 2  Backend API   │──────▶│ LXC 3  PostgreSQL    │
│ (Android Studio)   │       │ - TLS termination    │ :8000 │ - Python / FastAPI   │ :5432 │ - customers, laptops │
│                    │       │ - reverse proxy /api │       │ - search & business  │       │ - tickets            │
│ Web browser        │──────▶│ - serves web frontend│       │   rules              │       │ - agreements + PDFs  │
│ (web frontend)     │       │   static files       │       │ - assembles records  │       │ - Markdown guides    │
└────────────────────┘       └──────────────────────┘       └──────────────────────┘       └──────────────────────┘
```

Only Nginx is reachable from outside. The backend accepts connections only from Nginx, and PostgreSQL only from the backend (see [deployment.md](deployment.md)).

## Layers and responsibilities

| Layer | Where | Owner | Responsibility |
|---|---|---|---|
| Presentation | Android app, web frontend (browser) | Android/Web teammate | Screens, navigation, rendering Markdown/HTML, opening PDFs. No business rules. |
| Edge / proxy | LXC 1, Nginx | (shared, TBD) | HTTPS, one public entry point, forwards `/api/*` to LXC 2, serves the web frontend files. |
| Application | LXC 2, FastAPI | **Backend (Dima)** | REST API, search, business rules (which agreement is in force, which guide version applies), joining related records into one response. |
| Data | LXC 3, PostgreSQL | Database teammate | Tables, constraints, indexes, full-text index, backups, import of sample data. |

### Inside the backend (LXC 2)

```
backend/app/
├── main.py          FastAPI app, router registration, /api/health
├── config.py        settings from environment variables (.env / systemd EnvironmentFile)
├── auth.py          X-API-Key check for all /api/* endpoints except /api/health
├── errors.py        503 when the database is down, JSON 500s, request log + X-Request-ID
├── db.py            PostgreSQL connection pool (psycopg 3)
├── schemas.py       response models = the JSON contract (Pydantic)
├── repository.py    ALL SQL queries (data access layer)
├── guide_render.py  Markdown -> HTML, rewriting links between guides
├── rag/             Ask feature: split guides/agreements into sections, retrieve passages (ADR-011)
└── routers/         one file per resource: customers, devices, tickets, agreements, guides
```

Request flow: logging middleware → API key check → `router` (HTTP: validates parameters) → `repository` (SQL) → PostgreSQL → `router` combines the rows → `schemas` validate and serialise them to JSON.

## How the core scenario flows through the system

*"A customer calls on Friday evening because laptop LT-1042 will not start."*

1. The technician types `LT-1042` in the client. The client calls `GET /api/devices/LT-1042`.
2. Nginx forwards the request to the backend.
3. The backend queries PostgreSQL for the laptop, its customer (CUST-002 West Quay Accounting), the agreements in force today (AGR-002-2026B Premium) and the laptop's tickets (HD-230, and the earlier incident HD-218). It returns them as one JSON response.
4. The technician taps the agreement. The client opens `GET /api/agreements/AGR-002-2026B/pdf` to check the loan laptop terms.
5. The technician searches guides for `loan` or `after hours` (`GET /api/guides?q=loan`). Only published versions in force are returned, so the draft v3 is not shown. They open `GET /api/guides/GUIDE-101` and follow the link to `GUIDE-103` (after-hours support).

## Key design decisions
See [decisions.md](decisions.md).
