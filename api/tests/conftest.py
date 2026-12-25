"""Tests run on a real PostgreSQL database, built by the real migrations."""

import os

os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://jobdesk:jobdesk@localhost:5433/jobdesk_test",
)
os.environ["JWT_SECRET"] = "for-tests-only-" + "x" * 32
os.environ["COOKIE_SECURE"] = "false"
os.environ["ANTHROPIC_API_KEY"] = "not-a-real-key"

import json

import anthropic
import httpx2
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import reader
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
        db.execute(
            text(
                "TRUNCATE file_reads, job_files, jobs, users, companies RESTART IDENTITY CASCADE"
            )
        )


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


READING = {
    "customer_name": "Sam Sample",
    "phone": "555-0100",
    "email": "sam@example.com",
    "address": "12 Sample Street, Springfield",
    "appliance": "boiler",
    "make_model": None,
    "problem": "No hot water since Monday.",
    "urgency": "normal",
    "preferred_visit": None,
    "unclear_fields": [],
}


class FakeClaude:
    """Stands in for the Claude servers. The real Claude package still runs."""

    def __init__(self):
        self.requests = []
        self.status = 200
        self.stop_reason = "end_turn"
        self.reading = dict(READING)
        self.text = None

    def answer(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(json.loads(request.content))
        if self.status != 200:
            error = {"type": "api_error", "message": "planted"}
            return httpx2.Response(self.status, json={"type": "error", "error": error})
        text = self.text if self.text is not None else json.dumps(self.reading)
        return httpx2.Response(
            200,
            json={
                "id": "msg_test",
                "type": "message",
                "role": "assistant",
                "model": "claude-opus-5-6",
                "content": [{"type": "text", "text": text}],
                "stop_reason": self.stop_reason,
                "stop_sequence": None,
                "usage": {"input_tokens": 1500, "output_tokens": 200},
            },
        )


@pytest.fixture(autouse=True)
def claude(monkeypatch):
    """Used by every test, so no test can ever call, or pay for, the real Claude."""
    fake = FakeClaude()

    def make_client():
        transport = httpx2.MockTransport(fake.answer)
        return anthropic.Anthropic(
            api_key="not-a-real-key",
            max_retries=0,
            http_client=anthropic.DefaultHttpxClient(transport=transport),
        )

    monkeypatch.setattr(reader, "make_client", make_client)
    return fake
