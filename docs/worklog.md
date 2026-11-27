# Work log

What was done, by whom, and how it was verified. Newest entries at the top.

---

## 2026-11-27 · Dima (backend): project bootstrap

**Analysis**
- Read the assignment (Moodle: Specifications, Architecture, Workflow & Assessment, Optional RAG, Optional Web frontend, UI mockups) and the sample data pack.
- Team (so far 3 people): backend (Dima), database, Android + web frontend.

**Done**
1. **Repository structure**: `backend/`, `database/`, `deploy/`, `docs/`, `sample-data/` (the course sample data, unchanged).
2. **API contract**: [api.md](api.md) with every endpoint, its parameters and real example responses. [openapi.json](openapi.json) was exported from the running server.
3. **Backend (FastAPI)**: customers, devices, tickets, agreements (+ PDF), guides (full-text search, versions, historical lookup, Markdown→HTML, link rewriting), health check.
4. **Database draft**: [database/schema.sql](../database/schema.sql) and an import script for all sample files (CSV, JSON, PDF, Markdown with front matter).
5. **Docs**: [architecture.md](architecture.md), [database.md](database.md), [deployment.md](deployment.md) (+ Nginx config and systemd unit in `deploy/`), [development.md](development.md), [decisions.md](decisions.md) (ADR-001…006), [backlog.md](backlog.md).

**Verified**
- Local PostgreSQL 17.10 (portable binaries) + Python 3.14.
- `pytest`: 28 tests passed. They cover the demo scenarios: LT-1042 → CUST-002, current agreement AGR-002-2026B, tickets HD-230/HD-218; HD-210 without a device; the PDF opens; the loan guide search returns v2.0 and not the draft v3.0; on 2026-11-12 it returns v1.0 (Office A); the agreement end date is inclusive.
- Import script run twice against the same database: no duplicates (idempotent).
- Ran uvicorn and called the endpoints with curl; the responses are in api.md.

**Not done yet / next**
- Not deployed to Proxmox yet (deployment.md is a draft with placeholder IPs).
- Review the API contract with the Android/Web teammate, and the schema with the DB teammate.
- Create the GitHub Projects board from backlog.md.
