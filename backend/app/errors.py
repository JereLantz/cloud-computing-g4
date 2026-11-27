"""Error handling and request logging.

- Database unreachable (connection refused, pool exhausted, server restarting)
  -> 503 Service Unavailable {"detail": "Database unavailable"}.
  503 tells clients "temporary, try again later", unlike 500 which means a bug.
- Any other unexpected error -> 500 {"detail": "Internal server error"}.
  The full traceback goes to the log only, never to the client.
- Every request is logged with method, path, status code and duration, and
  gets an X-Request-ID response header that also appears in the log line, so
  a client error report can be matched with the server log.
"""

import logging
import time
import uuid

import psycopg
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from psycopg_pool import PoolTimeout

log = logging.getLogger("companybrain")
access_log = logging.getLogger("companybrain.access")


def setup_logging(level: str) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
    )


def install(app: FastAPI) -> None:
    @app.exception_handler(psycopg.OperationalError)
    @app.exception_handler(PoolTimeout)
    async def database_unavailable(request: Request, exc: Exception):
        log.error("Database unavailable on %s %s: %s", request.method, request.url.path, exc)
        return JSONResponse(status_code=503, content={"detail": "Database unavailable"})

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        log.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    @app.middleware("http")
    async def access_logging(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        start = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            response.headers["X-Request-ID"] = request_id
            return response
        finally:
            ms = (time.perf_counter() - start) * 1000
            access_log.info(
                "%s %s %s %d %.1fms",
                request_id, request.method, request.url.path, status, ms,
            )
