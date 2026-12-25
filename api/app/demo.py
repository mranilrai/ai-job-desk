"""The public demo. Each visitor gets a private copy, so nobody sees another's uploads."""

import secrets
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Company, FileRead, Job, JobFile, JobStatus, User

FILES = Path(__file__).parent / "demo_files"

# Invented people and addresses. The pins are spread over Springfield, Illinois.
JOBS = [
    (
        "01-typed.pdf",
        "application/pdf",
        {
            "status": JobStatus.APPROVED,
            "customer_name": "Maya Sample",
            "phone": "555-0101",
            "email": "maya@example.com",
            "address": "14 Sample Street, Springfield",
            "appliance": "Boiler",
            "make_model": "Norvane Eco 24",
            "problem": "No hot water since Monday, heating still works.",
            "urgency": "normal",
            "preferred_visit": "Tuesday morning",
            "lat": 39.7990,
            "lng": -89.6440,
        },
    ),
    (
        "26-chat.png",
        "image/png",
        {
            "status": JobStatus.APPROVED,
            "customer_name": "Tara Exampleby",
            "phone": "555-0126",
            "address": "19 Sample Bank, Hilltown",
            "appliance": "Fridge",
            "make_model": "Polarbox F100",
            "problem": "Loud buzzing sound from the fridge.",
            "urgency": "normal",
            "preferred_visit": "Tomorrow after 4 pm",
            "lat": 39.7720,
            "lng": -89.6810,
        },
    ),
    (
        "17-scan.pdf",
        "application/pdf",
        {
            "customer_name": "Ivan Madeup",
            "phone": "555-0117",
            "email": "ivan@example.com",
            "address": "Walk, Springfield",
            "appliance": "Fridge",
            "problem": "Light on but not cold.",
            "urgency": "normal",
            "unclear_fields": ["address"],
        },
    ),
    (
        "16-scan.pdf",
        "application/pdf",
        {
            "customer_name": "Rosa Testa",
            "phone": "555-0",
            "address": "29 Sample Row, Hilltown",
            "appliance": "Washing machine",
            "make_model": "Brightwash W300",
            "problem": "Door will not open after the wash.",
            "urgency": "normal",
            "lat": 39.8230,
            "lng": -89.6620,
            "unclear_fields": ["phone"],
        },
    ),
    (
        "21-hand.jpg",
        "image/jpeg",
        {
            "customer_name": "Jonas Testberg",
            "phone": "555-0121",
            "address": "16 Sample Crescent, Springfield",
            "appliance": "Boiler",
            "problem": "Boiler leaking, water coming through the ceiling.",
            "urgency": "urgent",
            "preferred_visit": "Today",
            "lat": 39.7850,
            "lng": -89.6130,
        },
    ),
]


class TooManyDemos(Exception):
    pass


def create_demo(db: Session) -> User:
    # One at a time, so visitors at the same moment cannot slip past the limit.
    db.execute(text("SELECT pg_advisory_xact_lock(2)"))
    delete_old_demos(db)
    count = db.scalar(select(func.count(Company.id)).where(Company.is_demo))
    if count >= settings.max_demos_per_day:
        db.commit()
        raise TooManyDemos

    company = Company(name="Demo Repairs", is_demo=True)
    # "!" can never match a password, so the only way in is the visitor's cookie.
    email = f"demo-{secrets.token_hex(8)}@example.com"
    user = User(company=company, email=email, password_hash="!")
    db.add(user)
    db.flush()
    for name, media_type, fields in JOBS:
        job = Job(company_id=company.id, **fields)
        if job.status == JobStatus.APPROVED:
            job.decided_by, job.decided_at = user.id, datetime.now(UTC)
        db.add(job)
        db.flush()
        data = (FILES / name).read_bytes()
        db.add(JobFile(job_id=job.id, filename=name, media_type=media_type, data=data))
    db.commit()
    return user


def delete_old_demos(db: Session) -> None:
    day_ago = datetime.now(UTC) - timedelta(hours=24)
    old = select(Company.id).where(Company.is_demo, Company.created_at < day_ago)
    jobs = select(Job.id).where(Job.company_id.in_(old))
    db.execute(delete(JobFile).where(JobFile.job_id.in_(jobs)))
    db.execute(delete(Job).where(Job.company_id.in_(old)))
    db.execute(delete(FileRead).where(FileRead.company_id.in_(old)))
    db.execute(delete(User).where(User.company_id.in_(old)))
    db.execute(delete(Company).where(Company.id.in_(old)))
