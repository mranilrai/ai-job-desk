"""Create an account, sign in, sign out."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.demo import TooManyDemos, create_demo
from app.models import Company, User
from app.schemas import SignIn, SignUp, UserOut
from app.security import (
    COOKIE,
    current_user,
    hash_password,
    password_matches,
    set_session_cookie,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        company_name=user.company.name,
        is_demo=user.company.is_demo,
    )


@router.post("/sign-up", status_code=201)
def sign_up(
    body: SignUp, response: Response, db: Annotated[Session, Depends(get_db)]
) -> UserOut:
    user = User(
        company=Company(name=body.company_name),
        email=body.email.lower(),
        password_hash=hash_password(body.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # The database's unique rule decides, so two sign-ups at once are safe.
        db.rollback()
        raise HTTPException(409, "That email already has an account.") from None
    set_session_cookie(response, user.id)
    return user_out(user)


@router.post("/sign-in")
def sign_in(
    body: SignIn, response: Response, db: Annotated[Session, Depends(get_db)]
) -> UserOut:
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not password_matches(body.password, user.password_hash if user else None):
        raise HTTPException(401, "Wrong email or password.")
    set_session_cookie(response, user.id)
    return user_out(user)


@router.post("/demo", status_code=201)
def start_demo(response: Response, db: Annotated[Session, Depends(get_db)]) -> UserOut:
    """Gives a visitor their own company with sample jobs. No sign-up needed."""
    try:
        user = create_demo(db)
    except TooManyDemos:
        raise HTTPException(429, "The demo is full today. Try again tomorrow.") from None
    set_session_cookie(response, user.id)
    return user_out(user)


@router.post("/sign-out", status_code=204)
def sign_out(response: Response) -> None:
    response.delete_cookie(COOKIE)


@router.get("/me")
def me(user: Annotated[User, Depends(current_user)]) -> UserOut:
    return user_out(user)
