# Local development (backend)

## Requirements
- Python 3.11+ (developed with 3.14)
- PostgreSQL 15+ running locally (any install works, e.g. the official installer or the portable zip from EDB)

## First-time setup (Windows PowerShell)

```powershell
cd backend
py -3.14 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env        # then edit DATABASE_URL in .env
```

Create the database (in `psql` as the postgres user):
```sql
CREATE DATABASE companybrain;
CREATE DATABASE companybrain_test;   -- used by the tests, gets wiped
```

Import the sample data:
```powershell
.venv\Scripts\python -m scripts.import_sample_data
```

## Run the API
```powershell
.venv\Scripts\python -m uvicorn app.main:app --reload
```
- Swagger UI: http://localhost:8000/docs
- Example: http://localhost:8000/api/devices/LT-1042?on=2026-11-20

The Android emulator reaches the host computer at `http://10.0.2.2:8000`.

## Run the tests
```powershell
$env:TEST_DATABASE_URL = "postgresql://postgres@localhost:5432/companybrain_test"
.venv\Scripts\python -m pytest
```
`tests/test_api.py` follows the demo scenarios in `sample-data/README.md`.
Without `TEST_DATABASE_URL` the API tests are skipped (the Markdown unit tests still run).

## Regenerate docs/openapi.json
With the server running:
```powershell
curl.exe -s http://localhost:8000/openapi.json -o ..\docs\openapi.json
```

## Git workflow
- `main` is always deployable. Work on a branch `feature/<short-name>` (e.g. `feature/backend-guides`).
- Open a pull request, and have at least one teammate review it before merging.
- Link the PR to its issue / GitHub Projects card (`Closes #12`).
- Change `docs/api.md` in the **same PR** as any API change.
