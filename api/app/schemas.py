"""Shapes of the data that comes in and goes out of the API."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import JobStatus

FieldName = Literal[
    "customer_name",
    "phone",
    "email",
    "address",
    "appliance",
    "make_model",
    "problem",
    "urgency",
    "preferred_visit",
]


class SignUp(BaseModel):
    company_name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class SignIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class UserOut(BaseModel):
    id: int
    email: str
    company_name: str
    is_demo: bool


class JobFields(BaseModel):
    # An unknown field name is an error, not silently ignored.
    model_config = ConfigDict(extra="forbid")

    customer_name: str | None = Field(None, max_length=200)
    phone: str | None = Field(None, max_length=50)
    email: EmailStr | None = None
    address: str | None = Field(None, max_length=500)
    appliance: str | None = Field(None, max_length=100)
    make_model: str | None = Field(None, max_length=200)
    problem: str | None = Field(None, max_length=5000)
    urgency: Literal["low", "normal", "urgent"] | None = None
    preferred_visit: str | None = Field(None, max_length=200)


class JobCreate(JobFields):
    unclear_fields: list[FieldName] = []


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: JobStatus
    customer_name: str | None
    phone: str | None
    email: str | None
    address: str | None
    appliance: str | None
    make_model: str | None
    problem: str | None
    urgency: str | None
    preferred_visit: str | None
    lat: float | None
    lng: float | None
    unclear_fields: list[str]
    decided_by: int | None
    decided_at: datetime | None
    created_at: datetime
