"""FastAPI application entry point.

Run locally:   uvicorn app.main:app --reload            (from the backend/ folder)
API docs:      http://localhost:8000/docs  (Swagger UI)   /openapi.json  (machine-readable)
"""

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from psycopg import Connection

from . import __version__, errors
from . import repository as repo
from .auth import auth_enabled, require_api_key
from .config import settings
from .db import get_conn, pool
from .routers import agreements, ask, customers, devices, guides, tickets
from .schemas import Health

errors.setup_logging(settings.log_level)
log = logging.getLogger("companybrain")


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not auth_enabled():
        log.warning("API_KEYS is empty: API key authentication is DISABLED (local development only)")
    pool.open(wait=False)  # do not crash at startup if the database is still booting
    yield
    pool.close()


app = FastAPI(
    title="Company Brain API",
    version=__version__,
    description=(
        "Backend API for Ember Island IT Services' Company Brain. "
        "Used by the Android client and the web frontend through the Nginx reverse proxy (LXC 1). "
        "Data is stored in PostgreSQL (LXC 3).\n\n"
        "All endpoints except `/api/health` require the `X-API-Key` header "
        "(click **Authorize** to set it here)."
    ),
    lifespan=lifespan,
)

errors.install(app)

if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )

protected = [Depends(require_api_key)]
app.include_router(customers.router, dependencies=protected)
app.include_router(devices.router, dependencies=protected)
app.include_router(tickets.router, dependencies=protected)
app.include_router(agreements.router, dependencies=protected)
app.include_router(guides.router, dependencies=protected)
app.include_router(ask.router, dependencies=protected)


@app.get(
    "/api/health",
    response_model=Health,
    tags=["System"],
    summary="Health check",
    responses={503: {"description": "Database unavailable"}},
)
def health(conn: Connection = Depends(get_conn)):
    """Returns ok when the API runs and can reach the database. No API key needed,
    so monitoring and the deployment check can call it."""
    repo.ping(conn)
    return {"status": "ok", "database": "ok", "version": __version__}
