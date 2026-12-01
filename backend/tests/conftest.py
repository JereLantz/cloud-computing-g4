"""Test setup: tests run against a real PostgreSQL database.

Set TEST_DATABASE_URL to an EMPTY database that may be wiped, e.g.
    TEST_DATABASE_URL=postgresql://postgres@localhost:5432/companybrain_test
Every test session drops and recreates the `public` schema of that database,
applies database/schema.sql and imports sample-data/.
Without TEST_DATABASE_URL the database tests are skipped.
"""

import os

import psycopg
import pytest

TEST_DB = os.getenv("TEST_DATABASE_URL")
if TEST_DB:
    os.environ["DATABASE_URL"] = TEST_DB  # must happen before `app` is imported
# Tests run without authentication unless a test switches it on (see test_auth_errors.py).
# Setting the variable (even empty) stops backend/.env from overriding it.
os.environ["API_KEYS"] = ""


@pytest.fixture(scope="session")
def client():
    if not TEST_DB:
        pytest.skip("TEST_DATABASE_URL is not set")

    from fastapi.testclient import TestClient

    from app.main import app
    from scripts.import_sample_data import DEFAULT_DATA_DIR, DEFAULT_SCHEMA, import_all

    # connect_timeout: fail fast with a clear error if PostgreSQL is not running (instead of hanging)
    with psycopg.connect(TEST_DB, connect_timeout=5) as conn:
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")
        import_all(conn, DEFAULT_DATA_DIR, DEFAULT_SCHEMA)

    with TestClient(app) as c:
        yield c


@pytest.fixture
def restore_guides(client):
    """Put the guides table back to the sample data after a test that edits guides."""
    yield
    from scripts.import_sample_data import DEFAULT_DATA_DIR, import_guides

    with psycopg.connect(TEST_DB) as conn:
        conn.execute("DELETE FROM guides WHERE source_path IS NULL")  # guides created by tests
        with conn.cursor() as cur:
            import_guides(cur, DEFAULT_DATA_DIR)  # upsert restores edited/published rows
