# Backlog

> **The live backlog is the GitHub Projects board: [Company Brain (Group 4)](https://github.com/users/distrix11/projects/1)**
> (columns *Todo → In Progress → Done*). Each row below is a GitHub issue (#1–#41), and its number prefix is the start of the issue title.
> This file is the snapshot from 2026-11-27 that the issues were created from. **Update the status on the board, not here.**

Legend: **B** = backend (Dima), **DB** = database, **A** = Android, **W** = web frontend, **All** = whole team.

## Epic 0: Team & workflow
| # | Task | Owner | Status |
|---|---|---|---|
| 0.1 | Create GitHub Projects board, convert this list to issues | All | To do |
| 0.2 | Agree on branch/PR rules (see docs/development.md) | All | To do |
| 0.3 | Book the progress check-in slot in Moodle | All | To do |
| 0.4 | Clarify the team size (we are 3 of 4) with the teacher | All | To do |

## Epic 1: API contract & backend core
| # | Task | Owner | Status |
|---|---|---|---|
| 1.1 | Draft API contract (docs/api.md) and review it with Android/Web | B | Done (draft), review: to do |
| 1.2 | FastAPI skeleton, config, connection pool, health check | B | Done |
| 1.3 | Customers: search + record | B | Done |
| 1.4 | Devices: search + record (owner, current agreement, tickets) | B | Done |
| 1.5 | Tickets: list + record (nullable device) | B | Done |
| 1.6 | Agreements: metadata + PDF download | B | Done |
| 1.7 | Guides: full-text search, versioning, open current/historical version, Markdown→HTML, link rewriting | B | Done |
| 1.8 | API tests for the demo scenarios | B | Done (47 tests) |
| 1.9 | API authentication: X-API-Key per client (ADR-007) | B | Done |
| 1.10 | Request logging + error handling for DB outages (503 instead of 500) | B | Done |

## Epic 2: Database
| # | Task | Owner | Status |
|---|---|---|---|
| 2.1 | Review draft schema (database/schema.sql), decide on PDF storage (ADR-004) | DB | To do |
| 2.2 | Roles: owner + least-privilege API role | DB | To do |
| 2.3 | Sample data import (backend/scripts/import_sample_data.py) on the server | DB + B | To do |
| 2.4 | Backup plan (pg_dump) | DB | To do |

## Epic 3: Deployment (Proxmox)
| # | Task | Owner | Status |
|---|---|---|---|
| 3.1 | Create 3 LXC containers, assign IPs, update docs/deployment.md | All | To do |
| 3.2 | LXC 3: PostgreSQL install + network access only from LXC 2 | DB | To do |
| 3.3 | LXC 2: backend as a systemd service | B | To do |
| 3.4 | LXC 1: Nginx reverse proxy + TLS + web frontend | B + W | To do |
| 3.5 | Firewall rules between the containers | All | To do |
| 3.6 | End-to-end test of the LT-1042 scenario on the real deployment | All | To do |

## Epic 4: Android client
| # | Task | Owner | Status |
|---|---|---|---|
| 4.1 | Screens: device lookup, customer record, ticket, guide search/view | A | To do |
| 4.2 | Open agreement PDF | A | To do |
| 4.3 | Render guides (content_html in a WebView or Markwon), handle /guides/{id} links | A | To do |
| 4.4 | HTTPS with self-signed certificate (network security config) | A | To do |

## Epic 5: Web frontend (optional)
| # | Task | Owner | Status |
|---|---|---|---|
| 5.1 | Quick lookup page: laptop ID → customer + agreement PDF | W | To do |
| 5.2 | Guide search + viewer | W | To do |
| 5.3a | Guide editing API: draft → edit → publish (ADR-009) | B | Done |
| 5.3b | (stretch) Markdown wiki editor UI in the web frontend | W | To do |

## Epic 6: RAG "Ask" (optional)
| # | Task | Owner | Status |
|---|---|---|---|
| 6.1 | Split guides by heading into sections; use agreements.pdf_text | B | To do |
| 6.2 | Retrieval: exact IDs (LT-…, CUST-…) + agreement in force + guide full-text search | B | To do |
| 6.3 | LLM call (Ollama on Proxmox or a course-provided endpoint), prompt with citations | B | To do |
| 6.4 | POST /api/ask + sources in the response | B | To do |
| 6.5 | Ask screen in the clients | A/W | To do |
| 6.6 | Test questions: two sources, draft vs published, unanswerable | B | To do |

## Epic 7: Documentation & presentation
| # | Task | Owner | Status |
|---|---|---|---|
| 7.1 | Keep architecture / api / deployment docs up to date | All | Ongoing |
| 7.2 | Everyone reads every part (interview: "not my part" is not accepted) | All | Ongoing |
| 7.3 | Final presentation + demo script (5 scenarios from sample-data/README.md) | All | To do |
