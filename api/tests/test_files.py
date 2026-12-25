import base64
import io

import pytest
from PIL import Image
from pypdf import PdfWriter
from sqlalchemy import text

from app.config import settings
from app.db import engine


def photo(kind="JPEG", size=(300, 200), **options):
    out = io.BytesIO()
    Image.new("RGB", size, "white").save(out, kind, **options)
    return out.getvalue()


def pdf(pages=1, password=None):
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(200, 200)
    if password:
        writer.encrypt(password)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def send(client, data, name="note.jpg"):
    return client.post("/api/jobs/from-file", files={"file": (name, data)})


def outcomes():
    with engine.connect() as db:
        return list(
            db.execute(text("SELECT outcome FROM file_reads ORDER BY id")).scalars()
        )


@pytest.mark.parametrize(
    ("data", "kind", "media_type"),
    [
        (photo("JPEG"), "image", "image/jpeg"),
        (photo("PNG"), "image", "image/png"),
        (photo("WEBP"), "image", "image/webp"),
        (pdf(), "document", "application/pdf"),
    ],
)
def test_file_becomes_a_job_to_review(new_client, claude, data, kind, media_type):
    client = new_client("ana")
    # The name is wrong on purpose: only the content decides the type.
    reply = send(client, data, name="wrong.txt")
    assert reply.status_code == 201
    job = reply.json()
    assert job["status"] == "needs_review"
    assert job["customer_name"] == "Sam Sample"
    assert job["unclear_fields"] == []

    [request] = claude.requests
    assert request["model"] == "claude-opus-5-6"
    file_block, instructions = request["messages"][0]["content"]
    assert file_block["type"] == kind
    assert instructions["type"] == "text"
    assert request["output_config"]["effort"] == "medium"
    assert request["output_config"]["format"]["type"] == "json_schema"

    original = client.get(f"/api/jobs/{job['id']}/file")
    assert original.content == data
    assert original.headers["content-type"] == media_type
    assert original.headers["x-content-type-options"] == "nosniff"


def test_sideways_big_photo_is_turned_and_made_smaller(new_client, claude):
    exif = Image.Exif()
    exif[0x0112] = 6  # "turn me 90 degrees"
    send(new_client("ana"), photo(size=(4000, 1000), exif=exif))
    sent = claude.requests[0]["messages"][0]["content"][0]["source"]["data"]
    assert Image.open(io.BytesIO(base64.b64decode(sent))).size == (500, 2000)


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"just some text",
        b"<svg xmlns='http://www.w3.org/2000/svg'/>",
        photo()[:200],
        photo("GIF"),
        b"%PDF-1.7 broken",
        pdf(pages=6),
        pdf(password="secret"),
        b"x" * (10 * 1024 * 1024 + 1),
    ],
    ids=["empty", "text", "svg", "cut", "gif", "bad-pdf", "long-pdf", "locked", "big"],
)
def test_bad_files_are_refused_before_claude_is_paid(new_client, claude, data):
    reply = send(new_client("ana"), data)
    assert reply.status_code == 422
    assert isinstance(reply.json()["detail"], str)
    assert claude.requests == []
    assert outcomes() == []


def test_unclear_fields_must_be_checked_before_approval(new_client, claude):
    claude.reading["unclear_fields"] = ["phone"]
    client = new_client("ana")
    url = f"/api/jobs/{send(client, photo()).json()['id']}"
    assert client.post(f"{url}/approve").status_code == 409
    client.patch(url, json={"phone": "555-0199"})
    assert client.post(f"{url}/approve").status_code == 200


def test_missing_must_have_and_invalid_values_are_flagged(new_client, claude):
    claude.reading.update(address=None, email="sam at example", make_model="M" * 300)
    job = send(new_client("ana"), photo()).json()
    assert job["unclear_fields"] == ["email", "address", "make_model"]
    assert job["email"] is job["address"] is job["make_model"] is None


@pytest.mark.parametrize(
    ("change", "status", "outcome"),
    [
        ({"status": 401}, 503, "not_set_up"),
        ({"status": 400}, 422, "cannot_read"),
        ({"status": 429}, 502, "unavailable"),
        ({"status": 529}, 502, "unavailable"),
        ({"stop_reason": "refusal"}, 422, "cannot_read"),
        (
            {"stop_reason": "schema_enforcement_failed", "text": '{"cust'},
            422,
            "cannot_read",
        ),
        ({"stop_reason": "max_tokens"}, 422, "cannot_read"),
    ],
)
def test_claude_problems_give_a_clear_answer_and_no_job(
    new_client, claude, change, status, outcome
):
    for name, value in change.items():
        setattr(claude, name, value)
    client = new_client("ana")
    assert send(client, photo()).status_code == status
    assert client.get("/api/jobs").json() == []
    assert outcomes() == [outcome]


def test_works_without_a_key_except_reading(new_client, claude, monkeypatch):
    monkeypatch.setattr(settings, "anthropic_api_key", None)
    client = new_client("ana")
    reply = send(client, photo())
    assert reply.status_code == 503
    assert "Claude API key" in reply.json()["detail"]
    assert claude.requests == []


def test_daily_limits(new_client, claude, monkeypatch):
    monkeypatch.setattr(settings, "daily_reads_per_company", 2)
    monkeypatch.setattr(settings, "daily_reads_total", 3)
    ana, ben = new_client("ana"), new_client("ben")
    claude.status = 529
    assert send(ana, photo()).status_code == 502  # a failed read counts
    claude.status = 200
    assert send(ana, photo()).status_code == 201
    assert send(ana, photo()).status_code == 429
    assert send(ben, photo()).status_code == 201
    assert send(ben, photo()).status_code == 429  # the limit for everyone together
    assert len(claude.requests) == 3  # refused uploads never reach Claude


def test_only_the_owner_can_see_the_file(new_client):
    ana, ben = new_client("ana"), new_client("ben")
    url = f"/api/jobs/{send(ana, photo()).json()['id']}/file"
    assert ben.get(url).status_code == 404
    assert new_client().get(url).status_code == 401
    assert send(new_client(), photo()).status_code == 401
