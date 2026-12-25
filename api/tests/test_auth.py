from datetime import UTC, datetime, timedelta

import jwt

from app.config import settings

ANA = {"email": "ana@example.com", "password": "long-test-password"}


def test_health(new_client):
    assert new_client().get("/api/health").json() == {"status": "ok"}


def test_sign_up_signs_you_in(new_client):
    me = new_client("ana").get("/api/auth/me")
    assert me.json()["company_name"] == "ana Repairs"
    assert "password" not in me.text


def test_cookie_is_hidden_from_page_scripts(new_client):
    new_client("ana")
    cookie = new_client().post("/api/auth/sign-in", json=ANA).headers["set-cookie"]
    assert "HttpOnly" in cookie
    assert "samesite=lax" in cookie.lower()


def test_email_can_be_used_once_whatever_the_capitals(new_client):
    new_client("ana")
    reply = new_client().post(
        "/api/auth/sign-up",
        json={"company_name": "Copy", **ANA, "email": "ANA@example.com"},
    )
    assert reply.status_code == 409


def test_wrong_password_and_unknown_email_look_the_same(new_client):
    new_client("ana")
    client = new_client()
    wrong = client.post("/api/auth/sign-in", json={**ANA, "password": "nope"})
    unknown = client.post("/api/auth/sign-in", json={**ANA, "email": "x@example.com"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_sign_out(new_client):
    client = new_client("ana")
    client.post("/api/auth/sign-out")
    assert client.get("/api/auth/me").status_code == 401


def test_expired_and_forged_cookies_are_refused(new_client):
    new_client("ana")
    now = datetime.now(UTC)
    expired = {"sub": "1", "exp": now - timedelta(minutes=1)}
    valid = {"sub": "1", "exp": now + timedelta(hours=1)}
    for claims, secret in [(expired, settings.jwt_secret), (valid, "y" * 40)]:
        client = new_client()
        client.cookies.set("session", jwt.encode(claims, secret, algorithm="HS256"))
        assert client.get("/api/auth/me").status_code == 401
