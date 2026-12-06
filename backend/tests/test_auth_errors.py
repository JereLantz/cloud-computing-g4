"""API key authentication and error handling (503 when the database is down)."""

import dataclasses

import psycopg
import pytest
from psycopg_pool import PoolTimeout

from app import config
from app import repository as repo
from app.db import get_conn
from app.main import app


@pytest.fixture
def api_keys(monkeypatch):
    """Switch authentication on with two valid keys for one test."""
    monkeypatch.setattr(
        config, "settings", dataclasses.replace(config.settings, api_keys=frozenset({"android-key", "web-key"}))
    )


def test_missing_key_is_rejected(client, api_keys):
    r = client.get("/api/customers")
    assert r.status_code == 401
    assert r.json()["detail"].startswith("Missing or invalid API key")
    assert r.headers["www-authenticate"] == "ApiKey"


def test_wrong_key_is_rejected(client, api_keys):
    assert client.get("/api/customers", headers={"X-API-Key": "nope"}).status_code == 401


def test_each_valid_key_is_accepted(client, api_keys):
    for key in ("android-key", "web-key"):
        assert client.get("/api/devices/LT-1042", headers={"X-API-Key": key}).status_code == 200


def test_health_needs_no_key(client, api_keys):
    assert client.get("/api/health").status_code == 200


def test_auth_disabled_without_keys(client):
    assert client.get("/api/customers").status_code == 200


def test_health_returns_503_when_database_down(client, monkeypatch):
    def broken(conn):
        raise psycopg.OperationalError("connection refused")

    monkeypatch.setattr(repo, "ping", broken)
    r = client.get("/api/health")
    assert r.status_code == 503
    assert r.json() == {"detail": "Database unavailable"}


def test_endpoint_returns_503_when_pool_exhausted(client):
    def no_connection():
        raise PoolTimeout("couldn't get a connection after 5.00 sec")

    app.dependency_overrides[get_conn] = no_connection
    try:
        r = client.get("/api/customers")
    finally:
        app.dependency_overrides.clear()
    assert r.status_code == 503


def test_request_id_header(client):
    r = client.get("/api/health")
    assert len(r.headers["x-request-id"]) == 12
    r = client.get("/api/health", headers={"X-Request-ID": "from-android-42"})
    assert r.headers["x-request-id"] == "from-android-42"
