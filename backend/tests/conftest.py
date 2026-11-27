"""Test setup: tests run against a real PostgreSQL database.

Set TEST_DATABASE_URL to an EMPTY database that may be wiped, e.g.
    TEST_DATABASE_URL=postgresql://postgres@localhost:5432/companybrain_test
Every test session drops and recreates the `public` schema of that database,
applies database/schema.sql and imports sample-data/.
Without TEST_DATABASE_URL the tests are skipped.
"""

import os

import psycopg
import pytest

TEST_DB = os.getenv("TEST_DATABASE_URL")
if TEST_DB:
    os.environ["DATABASE_URL"] = TEST_DB  # must happen before `app` is imported


@pytest.fixture(scope="session")
def client():
    if not TEST_DB:
        pytest.skip("TEST_DATABASE_URL is not set")

    from fastapi.testclient import TestClient

    from app.main import app
    from scripts.import_sample_data import DEFAULT_DATA_DIR, DEFAULT_SCHEMA, import_all

    with psycopg.connect(TEST_DB) as conn:
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")
        import_all(conn, DEFAULT_DATA_DIR, DEFAULT_SCHEMA)

    with TestClient(app) as c:
        yield c
