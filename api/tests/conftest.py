"""Tests run on a real PostgreSQL database, built by the real migrations."""

import os

os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://jobdesk:jobdesk@localhost:5433/jobdesk_test",
)
os.environ["JWT_SECRET"] = "for-tests-only-" + "x" * 32
os.environ["COOKIE_SECURE"] = "false"

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def tables():
    # The tests wipe tables, so refuse any database not named as a test one.
    assert engine.url.database.endswith("_test")
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def clean_tables(tables):
    with engine.begin() as db:
        db.execute(text("TRUNCATE jobs, users, companies RESTART IDENTITY CASCADE"))


@pytest.fixture
def new_client():
    """Makes a browser-like client. With a name, it is signed in to its own company."""

    def make(name: str | None = None) -> TestClient:
        client = TestClient(app)
        if name:
            reply = client.post(
                "/api/auth/sign-up",
                json={
                    "company_name": f"{name} Repairs",
                    "email": f"{name}@example.com",
                    "password": "long-test-password",
                },
            )
            assert reply.status_code == 201
        return client

    return make
