"""Password hashing and the signed sign-in cookie."""

from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import Cookie, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import User

COOKIE = "session"
hasher = PasswordHasher()
# Checked when the email is unknown, so both failures take about the same time.
DUMMY_HASH = hasher.hash("not-a-real-password")


def hash_password(password: str) -> str:
    return hasher.hash(password)


def password_matches(password: str, password_hash: str | None) -> bool:
    try:
        hasher.verify(password_hash or DUMMY_HASH, password)
    except (VerifyMismatchError, InvalidHashError):
        return False
    return password_hash is not None


def set_session_cookie(response: Response, user_id: int) -> None:
    lifetime = timedelta(hours=settings.session_hours)
    token = jwt.encode(
        {"sub": str(user_id), "exp": datetime.now(UTC) + lifetime},
        settings.jwt_secret,
        algorithm="HS256",
    )
    response.set_cookie(
        COOKIE,
        token,
        max_age=int(lifetime.total_seconds()),
        httponly=True,  # page scripts cannot read it
        samesite="lax",  # other sites cannot send it with a POST
        secure=settings.cookie_secure,
    )


def current_user(
    db: Annotated[Session, Depends(get_db)],
    session: Annotated[str | None, Cookie()] = None,
) -> User:
    not_signed_in = HTTPException(401, "Please sign in.")
    if session is None:
        raise not_signed_in
    try:
        claims = jwt.decode(
            session,
            settings.jwt_secret,
            algorithms=["HS256"],
            options={"require": ["sub", "exp"]},
        )
    except jwt.InvalidTokenError:
        raise not_signed_in from None
    user = db.get(User, int(claims["sub"]))
    if user is None:
        raise not_signed_in
    return user
