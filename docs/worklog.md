# Work log

What was done, by whom, and how it was verified. Newest entries at the top.

---

## 2026-12-03 · Dima: certificate check and Android connection guide
- Status check: no open PRs, CI on `main` green, `https://vamk.net:33010` and `/api/health` ok, no 5xx errors on LXC 2 in 24 h.
- **Found:** the live HTTPS certificate is issued for `CN=companybrain.local` with **no subjectAltName**. Browsers only warn, but Android checks the host name against the SAN and would refuse the connection (`Hostname vamk.net not verified`) even with the certificate trusted.
- deployment.md: the `openssl` command now adds `subjectAltName=DNS:vamk.net,IP:10.0.3.110` (tested locally: the SAN appears), plus a command to check a live certificate. Regenerating it on LXC 1 is Jere's step.
- New [android-client.md](android-client.md) for Immu: internet permission, network security config that trusts our certificate only for `vamk.net`, the API key from `local.properties` → `BuildConfig`, a small `ApiClient` (OkHttp + org.json, background thread, error messages for 401/404/503), laptop lookup, opening the agreement PDF through a FileProvider, guides in a WebView with `/guides/{id}` links, troubleshooting.
- The Java snippets were not compiled here (no Android SDK on this machine). They use only OkHttp and Android/AndroidX classes the project already has.
- Next: after the certificate is regenerated, add its public part as `deploy/certs/companybrain.crt`.

---

## 2026-12-03 · Dima: firewall on LXC 2, board cleanup
- HTTPS works from outside after Jere pulled the new Nginx config: `https://vamk.net:33010/api/health` → ok.
- Board: closed #17 (sample data imported), #21 (backend systemd service) and #22 (Nginx with HTTPS). Left #45 to Jere, since it is his issue.
- Merged **#53** (RAG retrieval, CI green) and closed #33 and #34. The firewall PR #54 was then updated with `main` (conflict only in this work log).
- **Firewall on LXC 2** (issue #23): an nftables table `inet companybrain` lets port 8000 accept only 10.0.3.110 (Nginx) and localhost. The rule file is [`deploy/nftables/companybrain-lxc2.nft`](../deploy/nftables/companybrain-lxc2.nft), loaded at boot through `include "/etc/nftables.d/*.nft"` in `/etc/nftables.conf`.

**Verified**
- Before the rule: LXC 3 → `10.0.3.111:8000` was open. After: blocked (the drop counter counts the attempts).
- Through Nginx from outside: `https://vamk.net:33010/api/health` → 200. Localhost on LXC 2 → ok. SSH unaffected.
- `systemctl restart nftables` (the same files are loaded at boot) → the table and its 3 rules are back, the API still works.

---

## 2026-12-02 · Dima: PRs #51 and #42 merged
- Jere confirmed that we can merge our own PRs (GitHub never lets the author *approve* their own PR, and `main` has no branch protection). Merged **#51** (CI) and **#42** (backend auth, errors, guide editing, deployment docs).
- CI on `main` after the merges: green, 28 tests after #51 and 47 after #42. Issues #13, #14 and #31 closed automatically and moved to *Done* on the board.
- **Mistake:** #42 was merged with "delete branch", while PR #52 (RAG) was based on that branch. GitHub closed #52 instead of retargeting it. The code was not lost (branch `feature/backend-rag-retrieval`). The branch was updated with `main` (conflict only in this work log) and opened again as a new PR against `main`.
- Lesson: when a PR is stacked on another, retarget it to `main` **before** merging and deleting the base branch.
- Local note: Python 3.14 was replaced by 3.15 (Python Install Manager), so the local `backend/.venv` was recreated with 3.15. All dependencies install and the tests pass.

---

## 2026-12-01 · Dima: backend deployed on LXC 2
**Done**
- SSH key login (ed25519) for LXC 2 and LXC 3. The password is no longer needed for deployment.
- **LXC 3:** the PostgreSQL cluster had been initialised as `SQL_ASCII` (the containers have no system locale). The `companybrain` database was still empty (0 relations, no sessions), so it was dropped and recreated as **UTF-8** (`C.UTF-8`) with the same owner. The user, password and `pg_hba.conf` were unchanged.
- **LXC 2** (Debian 13, Python 3.13): installed `python3-venv`, `git` and `curl`, created the system user `companybrain`, cloned the PR #42 branch to `/opt/companybrain`, venv + requirements.
- `/etc/companybrain/backend.env` was created by the new script [`deploy/scripts/companybrain-make-env`](../deploy/scripts/companybrain-make-env). Dima entered the DB password himself, and the script generated the two API keys on the server. The secrets never went through Git or chat.
- Schema + sample data imported (3 customers, 12 laptops, 9 tickets, 4 agreements, 8 guides). systemd service `companybrain-api` enabled and started.
- deployment.md updated with what was different from the plan: no `sudo` (use `runuser`), `curl` not installed, UTF-8 database, the env script, switching LXC 2 to `main` after the merge.

**Verified (on LXC 2)**
- `/api/health` → `{"status":"ok","database":"ok","version":"0.2.0"}`. Without a key → 401.
- With a key: LT-1042 → West Quay Accounting, AGR-002-2026B, HD-230/HD-218. GUIDE-101 → v2.0 with the en dash intact (UTF-8 works). Search `loans` → GUIDE-101/102/104. The PDF → 200 `application/pdf`.
- From LXC 3 over the internal network: `http://10.0.3.111:8000/api/health` → ok (the same path Nginx will use).
- `systemctl restart` → the service comes back. It is enabled at boot and uses about 134 MB of the container's 512 MB.

**Open**
- LXC 1 still runs the old Nginx config (wrong upstream, no `/api` on port 80). Jere does `git pull` after PR #42 is merged.
- ~~Unused services on LXC 2~~ → done, see below.
- Firewall (issue #23): port 8000 on LXC 2 should accept only 10.0.3.110.

**Cleanup on LXC 2 (same day):** Apache (served the template's `info.php` publicly on `vamk.net:33011`), MariaDB (template `student_db`) and a local PostgreSQL (only the default empty `postgres` database) were **stopped and disabled, not removed**. Memory used went from 177 MB to 139 MB of 512 MB, and `vamk.net:33011` no longer answers. The backend kept running (`/api/health` ok). To undo: `systemctl enable --now apache2 mariadb postgresql`.

---

## 2026-12-01 · Dima: CI workflow and RAG retrieval
**CI** (branch `feature/ci-tests`): GitHub Actions workflow `.github/workflows/backend-tests.yml` runs pytest against a PostgreSQL 17 service container on every PR that touches the backend, database or sample data, and on pushes to `main`. Documented in development.md, badge in the README.

**RAG retrieval** (branch `feature/backend-rag-retrieval`, first built on top of PR #42, issues #33 and #34, ADR-011):
- `app/rag/chunking.py`: splits guides at `##` headings and agreement PDF text into metadata + sections, joining the hard-wrapped PDF lines.
- `app/rag/retrieval.py`: exact lookups for `LT-`/`CUST-`/`HD-` identifiers, agreement sections in force on the date, the best guide sections in force (PostgreSQL full-text search, OR-ed question words). Each passage has a citation number and a URL.
- `POST /api/ask/sources` returns the passages. `POST /api/ask` with a language model is still planned.

**Verified**
- `pytest`: 57 passed (10 new). LT-1042 scenario → laptop, HD-218, CUST-002, Premium agreement sections *Loan laptop coverage* and *After-hours handling*, loan guide v2.0. Not the expired agreement and not the draft (Office C). A pickup question on 2026-11-12 → v1.0 *Office A*. CUST-001 → *no loan entitlement*. The weather question → no passages. `LT-9999` → reported in `not_found`.
- The CI workflow's YAML was checked locally. It runs for real only on GitHub after the branch is pushed.

---

## 2026-12-01 · Dima: HTTPS on the forwarded port, merge of Jere's Nginx setup
- Jere set up Nginx on LXC 1 (PRs #47–#50): config and web frontend served from the Git clone in `/application` through symlinks. HTTPS did not work.
- Cause: the school forwards only `vamk.net:33010` → LXC 1 **port 80**, and there is no forward to 443. So `https://vamk.net:33010` reached a plain-HTTP server.
- Fix (ADR-010): `listen 80 ssl` with the self-signed certificate, plus a redirect from `http://` to `https://` (error 497). The 443 server block was removed.
- Fixed the backend address in the Nginx upstream: `10.0.0.112` → `10.0.3.111:8000` (LXC 2).
- `/api/` is now reachable on the public port too. Before, only the web frontend was served on port 80.
- Resolved the merge conflicts of PR #42 with `main` in `deploy/nginx/companybrain.conf` and `docs/deployment.md`.
- deployment.md: table of the school port forwards (SSH 23010–23012, web 33010–33012), the symlink/`git pull` update procedure, check commands, and the note that the password is never stored in Git.
- Not verified on the server yet: the config was not tested with `nginx -t` (Nginx is not installed locally). To do on LXC 1 after the merge.

---

## 2026-11-30 · Dima: real container IPs in the configs
- Merged `main` (PR #43 by JereLantz: real IPs, PostgreSQL set up on LXC 3) into the PR #42 branch.
- Replaced the remaining placeholder IPs: Nginx upstream → `10.0.3.111:8000`; uvicorn trusts proxy headers only from `10.0.3.110`; `DATABASE_URL` host → `10.0.3.112`; firewall notes and the health-check URL.
- Fixed the database name in the `createdb` command (`companybrain`) and noted that the public repo must never contain passwords or API keys.
- Checked the whole Git history: no real database password was ever committed (the docs use a placeholder).

---

## 2026-11-27 · Dima: GitHub Projects board
- Created the board [Company Brain (Group 4)](https://github.com/users/distrix11/projects/1) and issues #1–#41 from `docs/backlog.md`, plus labels `backend`, `database`, `android`, `web`, `deployment`, `team`, `optional`, `rag`.
- Status: 7 Done (#6–#12, already in `main`, closed), 7 In Progress, 27 Todo. Backend issues are assigned to distrix11; the other issues wait for teammates to assign themselves.
- Verified with `gh`: 41 issues, no duplicate titles, 41 items on the board.
- The board is owned by distrix11 (a user-owned board cannot be created in or linked to JereLantz's repository with `gh`). Access for teammates and the teacher is set in the board settings.

---

## 2026-11-27 · Dima (backend): authentication, error handling, guide editing API
Branch `feature/backend-auth-errors-guide-editing` · API version 0.2.0

**Done**
1. **API key authentication** (`app/auth.py`, ADR-007): every `/api/*` endpoint except `/api/health` requires `X-API-Key`. Keys come from `API_KEYS` (one per client). Empty = off, for local development only.
2. **Error handling and logging** (`app/errors.py`, ADR-008): database down → `503 {"detail": "Database unavailable"}`, unexpected errors → JSON 500 without a traceback. One log line per request with duration and an `X-Request-ID`. The pool waits at most 5 s for a connection.
3. **Guide editing API** for the optional wiki (ADR-009): create a guide or a new version as a draft, edit/delete drafts, publish (the old version is archived and keeps its period). Editor-written links `/guides/GUIDE-xxx` now also appear in `linked_guides`.
4. Docs updated: api.md (authentication, error table, editing endpoints), architecture.md, deployment.md (`API_KEYS` on LXC 2), decisions.md (ADR-007…009), backlog.md, `.env.example`, openapi.json.
5. Local development database: portable PostgreSQL 17 outside the repo (no admin rights or Windows service needed).

**Verified**
- `pytest`: 47 passed (19 new: auth, 503, request ID, the whole editing workflow including publishing the sample draft v3.0 and checking that 1.0/2.0/3.0 are returned for the right dates).
- Live with uvicorn + `API_KEYS=demo-key`: no key → 401, with key → 200. Stopped PostgreSQL → `/api/health` and `/api/customers` return 503 (after the 5 s pool timeout). Started PostgreSQL again → 200 without restarting the API.

**Not done**
- RAG `/api/ask`: needs a language model (Ollama or a course endpoint), so it waits for that decision.
- Deployment to Proxmox (needs the containers).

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
