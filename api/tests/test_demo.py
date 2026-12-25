from sqlalchemy import text

from app.config import settings
from app.db import engine
from tests.test_files import photo, send


def start(client):
    reply = client.post("/api/auth/demo")
    assert reply.status_code == 201
    return reply.json()


def test_a_visitor_gets_sample_jobs_with_their_files(new_client):
    client = new_client()
    assert start(client)["is_demo"] is True
    jobs = client.get("/api/jobs").json()
    assert len(jobs) == 5
    assert {job["status"] for job in jobs} == {"needs_review", "approved"}
    for job in jobs:
        assert client.get(f"/api/jobs/{job['id']}/file").status_code == 200


def test_visitors_do_not_share_anything(new_client):
    one, two = new_client(), new_client()
    start(one)
    start(two)
    job = one.get("/api/jobs").json()[0]
    assert two.get(f"/api/jobs/{job['id']}").status_code == 404


def test_nobody_can_sign_in_to_a_demo_with_a_password(new_client):
    email = start(new_client())["email"]
    reply = new_client().post("/api/auth/sign-in", json={"email": email, "password": "!"})
    assert reply.status_code == 401


def test_demo_has_a_smaller_reading_limit(new_client, monkeypatch):
    monkeypatch.setattr(settings, "daily_reads_per_demo", 1)
    client = new_client()
    start(client)
    assert send(client, photo()).status_code == 201
    assert send(client, photo()).status_code == 429


def test_old_demos_are_deleted_and_real_companies_stay(new_client):
    new_client("ana")
    old = new_client()
    start(old)
    send(old, photo())
    with engine.begin() as db:
        db.execute(text("UPDATE companies SET created_at = now() - interval '25 hours'"))
    start(new_client())
    assert old.get("/api/jobs").status_code == 401
    with engine.connect() as db:
        names = db.execute(text("SELECT name FROM companies ORDER BY id")).scalars()
        assert list(names) == ["ana Repairs", "Demo Repairs"]


def test_number_of_demos_is_limited(new_client, monkeypatch):
    monkeypatch.setattr(settings, "max_demos_per_day", 1)
    start(new_client())
    assert new_client().post("/api/auth/demo").status_code == 429


def test_changing_the_address_removes_the_old_pin(new_client):
    client = new_client()
    start(client)
    job = next(
        j for j in client.get("/api/jobs").json() if j["customer_name"] == "Rosa Testa"
    )
    url = f"/api/jobs/{job['id']}"
    assert client.patch(url, json={"address": job["address"]}).json()["lat"] == job["lat"]
    assert client.patch(url, json={"address": "1 Sample Hill"}).json()["lat"] is None
