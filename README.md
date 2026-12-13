# Company Brain: Ember Island IT Services

[![Backend tests](https://github.com/JereLantz/cloud-computing-g4/actions/workflows/backend-tests.yml/badge.svg)](https://github.com/JereLantz/cloud-computing-g4/actions/workflows/backend-tests.yml)

Group 4 project for **TT00BI78-3004 Cloud Computing** (VAMK).

Company Brain is an internal application for support technicians. A technician can look up a laptop, see its customer and support agreement, review past tickets, and search for the current support guide.

```
Android app / browser ──HTTPS──▶ LXC 1 Nginx ──HTTP──▶ LXC 2 Backend API (FastAPI) ──SQL──▶ LXC 3 PostgreSQL
```

## Repository layout

| Path | Contents |
|---|---|
| [`backend/`](backend) | REST API (Python, FastAPI). Runs in LXC 2 |
| [`database/`](database) | PostgreSQL schema. Runs in LXC 3 |
| [`deploy/`](deploy) | Nginx (LXC 1) and systemd (LXC 2) configuration |
| [`sample-data/`](sample-data) | Course sample data (customers, laptops, tickets, agreements, guides) |
| [`docs/`](docs) | Documentation (see below) |
| [`android/`](android) | Android client |
| [`web/`](web) | Web frontend *(Unfinished)* |

## Documentation

| Document | What it covers |
|---|---|
| [docs/architecture.md](docs/architecture.md) | Layers, what runs in each container, how a request flows |
| [docs/api.md](docs/api.md) | **API contract**: endpoints, parameters, example responses |
| [docs/database.md](docs/database.md) | Tables, relations, import of the sample data |
| [docs/deployment.md](docs/deployment.md) | Installing the three Proxmox LXC containers |
| [docs/android-client.md](docs/android-client.md) | Android app ↔ API: HTTPS with our certificate, API key, example code |
| [docs/development.md](docs/development.md) | Running the backend and tests locally, Git workflow |
| [docs/decisions.md](docs/decisions.md) | Design decisions and their reasons |
| [GitHub Projects board](https://github.com/users/distrix11/projects/1) | **Live backlog and task status** |
| [docs/backlog.md](docs/backlog.md) | Initial backlog snapshot the issues were created from |
| [docs/worklog.md](docs/worklog.md) | Log of work done and how it was verified |
| [docs/demo.md](docs/demo.md) | **Final presentation**: demo script, checklist, known limitations, likely questions |

## Quick start (backend)

```powershell
cd backend
py -3.14 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env                     # set DATABASE_URL
.venv\Scripts\python -m scripts.import_sample_data
.venv\Scripts\python -m uvicorn app.main:app --reload
```
Open http://localhost:8000/docs.
