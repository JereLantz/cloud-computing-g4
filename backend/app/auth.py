"""API key authentication.

Every /api/* endpoint except /api/health requires the header

    X-API-Key: <key>

Valid keys come from the API_KEYS environment variable (comma-separated), so
each client (Android, web, a teammate's test script) can get its own key and
one key can be revoked without touching the others.
If API_KEYS is empty, authentication is switched off: this is meant only for
local development, and a warning is logged at startup.

Keys are compared with secrets.compare_digest (constant time), so an attacker
cannot guess a key character by character from response times.
"""

import secrets

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

from . import config

# auto_error=False: we produce our own 401 message instead of FastAPI's 403.
_api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,
    description="API key given to each client. Ask the backend owner for one.",
)


def auth_enabled() -> bool:
    return bool(config.settings.api_keys)


def require_api_key(api_key: str | None = Security(_api_key_header)) -> None:
    if not auth_enabled():
        return
    if api_key and any(secrets.compare_digest(api_key, k) for k in config.settings.api_keys):
        return
    raise HTTPException(
        status_code=401,
        detail="Missing or invalid API key (header X-API-Key)",
        headers={"WWW-Authenticate": "ApiKey"},
    )
