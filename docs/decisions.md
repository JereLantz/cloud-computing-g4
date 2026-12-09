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

## ADR-007 Authentication with per-client API keys
*2026-11-27 · Dima · Accepted*

**Context:** The API was open to anyone who could reach Nginx. There are no end-user accounts in the spec. The users are internal support technicians.
**Alternatives:** (a) API key header; (b) HTTP Basic auth in Nginx; (c) user login with JWT tokens.
**Decision:** (a) `X-API-Key` header, checked in the backend (`app/auth.py`). Valid keys come from `API_KEYS` in the environment, one per client.
**Why:** Simple for Android (an OkHttp interceptor) and web (a `fetch` header), visible in Swagger (Authorize button), and testable. Separate keys can be revoked one by one. Keys are compared in constant time (`secrets.compare_digest`).
**Consequences:** It identifies the *client app*, not the person. If we need per-technician accounts (e.g. who edited a guide), move to (c). It only protects the traffic together with HTTPS (Nginx), since the key travels in a header. `/api/health` stays open for monitoring.

## ADR-008 Database errors return 503; every request is logged
*2026-11-27 · Dima · Accepted*

**Why:** When PostgreSQL (LXC 3) is down or restarting, it is a temporary problem, not a bug. 503 lets clients show "try again" instead of a crash. The connection pool waits at most 5 s for a connection, so the client does not hang for 30 s. The pool reconnects by itself when the database comes back (verified by stopping PostgreSQL during a test run). Each request gets an `X-Request-ID` that appears in the log, so a teammate's error report can be traced in `journalctl`.

## ADR-009 Guide editing: immutable published versions, draft → publish workflow
*2026-11-27 · Dima · Accepted*

**Context:** The optional web feature is a Markdown wiki editor. The data model already keeps versions (ADR-003), and demo scenario 3 asks whether a draft can take effect without publication.
**Decision:** Only drafts can be edited or deleted. Publishing a draft archives the previous published version, with `effective_until` = the day before the new `effective_from`. The publish date must be after the current version's start date. Both updates run in one transaction.
**Why:** The history can never be rewritten, so "what applied on date X" always has a correct answer, and nothing becomes visible to technicians before it is published.
**Consequences:** Fixing a typo in a published guide means publishing a new version (e.g. 2.1). There is no "who edited" field yet, because API keys identify clients, not people (ADR-007).

## ADR-010 HTTPS served on port 80 of LXC 1
*2026-12-01 · Dima, Jere · Accepted*

**Context:** The school network forwards only `vamk.net:33010` → LXC 1 port 80. There is no forward for port 443, so a normal HTTPS server on 443 cannot be reached from outside. The architecture requires HTTPS between the clients and Nginx, and the API key travels in a header, so it must not go over plain HTTP on the internet.
**Alternatives:** (a) plain HTTP on 80; (b) HTTPS on 80 (`listen 80 ssl`); (c) ask the teacher for a 443 forward.
**Decision:** (b) Nginx speaks TLS on port 80 with a self-signed certificate. A plain `http://` request gets Nginx's error 497, which we turn into a redirect to `https://` on the same host and port.
**Consequences:** The public URL is `https://vamk.net:33010`. Browsers warn about the self-signed certificate. The Android app must trust it with a network security config. If the teacher later gives a 443 forward, only the `listen` line changes.

## ADR-011 RAG retrieval: exact lookups + sections + PostgreSQL full-text search
*2026-12-01 · Dima · Accepted*

**Context:** The optional Ask feature must answer questions such as "LT-1042 will not start, does the agreement include a loan laptop, and who handles it on Friday evening?" from the company's own data, and show its sources.
**Decision:** Retrieval is built first and on its own (`app/rag/`, `POST /api/ask/sources`):
1. Exact lookups for identifiers in the question (`LT-`, `CUST-`, `HD-`), which give hard facts and the customer.
2. The agreement **in force on the date** for that customer, split into its sections (`Loan laptop coverage`, `After-hours handling`, …).
3. Guide sections (split at `##` headings) of the versions **in force on the date**, ranked with PostgreSQL full-text search. The question's words are OR-ed, so a long natural-language question still matches.
Sections are built on the fly from the stored Markdown and PDF text. Nothing is precomputed.
**Why:**
- Exact IDs and dates make the hard part (which agreement or guide applies) deterministic. A language model must not guess it.
- Section-level passages keep citations precise ("Loan laptop coverage" of AGR-002-2026B).
- Full-text search reuses PostgreSQL, with no extra service. Vector search is an option for later, as the assignment suggests.
- Drafts are never in force, so a draft that conflicts with a published guide cannot leak into an answer.
**Consequences:** Building sections at request time is fine for the sample size (8 guides, 4 agreements). With thousands of documents, sections would be stored in a table with a GIN index. Generation (`POST /api/ask`) will send exactly these passages to the model and must cite them.

## ADR-012 Ask answers are extractive (no language model)
*2026-12-09 · Dima · Accepted*

**Context:** The optional Ask feature should answer questions from the company's documents and show the sources. The teacher said we may use Ollama, but our containers have 512 MB RAM, 1 CPU and about 2 GB free disk. Even small useful language models need 2–4 GB RAM, and on one CPU an answer would take tens of seconds.
**Alternatives:** (a) a tiny model (~0.5B parameters) on an existing container: it fits only with swap, is slow and unreliable with citations, and takes memory from the database or backend; (b) more resources from the teacher, or a 4th container; (c) Ollama on a team member's laptop through a tunnel: not available when the laptop is off; (d) a commercial API: needs a paid key; (e) **an extractive answer** built from the retrieval results.
**Decision:** (e). `POST /api/ask` builds the answer from database facts (owner, agreement in force, newest ticket) plus sentences copied word for word from the matching agreement sections and published guides, ranked by how many words they share with the question. Every sentence cites its sources.
**Why:** It works now on our hardware and answers instantly. It never invents anything: each sentence is either a database fact or a quoted sentence, and a test checks this. The hard part, finding the *right* sources (agreement in force on the date, published guide version, never drafts), is the same deterministic retrieval a language model would need anyway (ADR-011).
**Consequences:** The answer reads like a list of quotes, not like written text, and it cannot combine or summarise information from several sources. Strictly speaking, this is retrieval plus extraction, not *generation*. If a model becomes available (b, c or d), it can replace the answer-building step and receive the same passages. The API (`mode` field) already allows a second mode.

