# Design decisions (ADR log)

Short records of *why* we chose something, so every team member can explain it in the final interview.
Format: context → decision → consequences. Add new entries at the bottom; do not delete old ones (mark them *Superseded*).

---

## ADR-001 Backend: Python + FastAPI
*2026-11-27 · Dima · Accepted*

**Context:** We need a REST API in LXC 2 that the Android app and the web frontend both use, and the course requires API documentation.
**Decision:** Python 3 with FastAPI, run by uvicorn.
**Why:**
- FastAPI generates OpenAPI/Swagger documentation from the code (`/docs`), so the API docs stay in sync with the implementation (spec 2.3).
- Pydantic response models (`app/schemas.py`) define the JSON contract in one place.
- The optional RAG feature has good Python libraries (pypdf for PDF text, Ollama HTTP client).
- Small and readable: easy for the whole team to explain.
**Consequences:** The server needs Python 3.11+ (Debian 12 ships 3.11). Async is not needed at our scale, so endpoints are plain sync functions running in FastAPI's thread pool.

## ADR-002 Database access: plain SQL with psycopg 3, no ORM
*2026-11-27 · Dima · Accepted*

**Decision:** All SQL lives in `app/repository.py`, using psycopg 3 with a connection pool.
**Why:** The database owner can read and review every query in one file. Full-text search (`tsvector`, `ts_headline`) is PostgreSQL-specific and easier in SQL than through an ORM. There is less "magic" to explain in the interview.
**Consequences:** Schema changes need manual changes to the queries. Parameters are always passed separately (`%(name)s`), never pasted into the SQL string, which prevents SQL injection.

## ADR-003 Guides stored in PostgreSQL, versioned by (guide_id, version)
*2026-11-27 · Dima · Accepted*

**Context:** The spec requires *one place* that holds the current version of each guide. The sample data has published, archived and draft versions of the same guide (GUIDE-101 v1/v2/v3).
**Decision:** The `guides` table has one row per version, with `status` and an effective period. The API decides "in force on date D" in SQL. Drafts are never in force.
**Why:** One source of truth, transactional updates, built-in full-text search with a GIN index, and later a web wiki editor can just `INSERT` a new version.
**Consequences:** `sample-data/guides/*.md` are only *import input*. After import, the database is the master copy.

## ADR-004 Agreement PDFs stored in the database (bytea)
*2026-11-27 · Dima · Proposed (to confirm with the DB owner)*

**Alternatives:** (a) `bytea` column; (b) files on disk in a container, with only the path in the DB.
**Decision:** (a) for now.
**Why:** All data in LXC 3, one `pg_dump` backs up everything, and the record and the PDF cannot get out of sync. The files are small (4 × ~30 KB).
**Consequences:** If PDFs become large or numerous, switch to (b).

## ADR-005 "Today" means Europe/Helsinki, and is overridable with `?on=`
*2026-11-27 · Dima · Accepted*

**Why:** Agreement validity and guide effective dates are calendar dates in Finnish business time. The `on` parameter makes demos reproducible (the scenarios happen on 2026-11-20) and answers historical questions ("pickup location on 12 November").

## ADR-006 Guide content returned as Markdown *and* HTML; links rewritten to guide IDs
*2026-11-27 · Dima · Accepted*

**Why:** The Android and web clients can render either. HTML rendering on the server means a client does not need a Markdown library, and escaping raw HTML protects the web frontend from script injection. Links in source files point to file names (`after-hours-support.md`), which clients don't know, so the backend rewrites them to `/guides/GUIDE-103`.
