"""FastAPI application entry point.

Run locally:   uvicorn app.main:app --reload            (from the backend/ folder)
API docs:      http://localhost:8000/docs  (Swagger UI)   /openapi.json  (machine-readable)
"""

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from psycopg import Connection

from . import __version__
from . import repository as repo
from .config import settings
from .db import get_conn, pool
from .routers import agreements, customers, devices, guides, tickets
from .schemas import Health


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool.open()
    yield
    pool.close()


app = FastAPI(
    title="Company Brain API",
    version=__version__,
    description=(
        "Backend API for Ember Island IT Services' Company Brain. "
        "Used by the Android client and the web frontend through the Nginx reverse proxy (LXC 1). "
        "Data is stored in PostgreSQL (LXC 3)."
    ),
    lifespan=lifespan,
)

if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

app.include_router(customers.router)
app.include_router(devices.router)
app.include_router(tickets.router)
app.include_router(agreements.router)
app.include_router(guides.router)


@app.get("/api/health", response_model=Health, tags=["System"], summary="Health check")
def health(conn: Connection = Depends(get_conn)):
    """Returns ok when the API runs and can reach the database. Used for monitoring and after deployment."""
    repo.ping(conn)
    return {"status": "ok", "database": "ok", "version": __version__}
