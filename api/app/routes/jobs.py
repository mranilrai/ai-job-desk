"""Jobs: create, list, edit, approve, reject. A company sees only its own."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Job, JobStatus, User
from app.schemas import JobCreate, JobFields, JobOut
from app.security import current_user

router = APIRouter(prefix="/api/jobs", tags=["jobs"])
Db = Annotated[Session, Depends(get_db)]
SignedIn = Annotated[User, Depends(current_user)]


def find_job(db: Session, user: User, job_id: int, *, lock: bool = False) -> Job:
    query = select(Job).where(Job.id == job_id, Job.company_id == user.company_id)
    if lock:
        # Hold the row, so two people cannot decide the same job at once.
        query = query.with_for_update()
    job = db.scalar(query)
    if job is None:
        # Another company's job gives the same answer as a missing one.
        raise HTTPException(404, "Job not found.")
    return job


def find_open_job(db: Session, user: User, job_id: int) -> Job:
    job = find_job(db, user, job_id, lock=True)
    if job.status != JobStatus.NEEDS_REVIEW:
        raise HTTPException(409, f"This job is already {job.status}.")
    return job


@router.post("", status_code=201, response_model=JobOut)
def create_job(body: JobCreate, user: SignedIn, db: Db) -> Job:
    job = Job(company_id=user.company_id, **body.model_dump())
    db.add(job)
    db.commit()
    return job


@router.get("", response_model=list[JobOut])
def list_jobs(
    user: SignedIn,
    db: Db,
    status: JobStatus | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[Job]:
    query = select(Job).where(Job.company_id == user.company_id)
    if status:
        query = query.where(Job.status == status)
    query = query.order_by(Job.id.desc()).limit(limit).offset(offset)
    return list(db.scalars(query))


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: int, user: SignedIn, db: Db) -> Job:
    return find_job(db, user, job_id)


@router.patch("/{job_id}", response_model=JobOut)
def edit_job(job_id: int, body: JobFields, user: SignedIn, db: Db) -> Job:
    job = find_open_job(db, user, job_id)
    changes = body.model_dump(exclude_unset=True)
    if "address" in changes and changes["address"] != job.address:
        job.lat = job.lng = None  # the old pin is no longer right
    for name, value in changes.items():
        setattr(job, name, value)
    # A person has now looked at these fields, so they are no longer unclear.
    job.unclear_fields = [f for f in job.unclear_fields if f not in changes]
    db.commit()
    return job


def decide(db: Session, job: Job, user: User, status: JobStatus) -> Job:
    job.status = status
    job.decided_by = user.id
    job.decided_at = datetime.now(UTC)
    db.commit()
    return job


@router.post("/{job_id}/approve", response_model=JobOut)
def approve_job(job_id: int, user: SignedIn, db: Db) -> Job:
    job = find_open_job(db, user, job_id)
    if job.unclear_fields:
        names = ", ".join(job.unclear_fields)
        raise HTTPException(409, f"Check these fields first: {names}.")
    return decide(db, job, user, JobStatus.APPROVED)


@router.post("/{job_id}/reject", response_model=JobOut)
def reject_job(job_id: int, user: SignedIn, db: Db) -> Job:
    job = find_open_job(db, user, job_id)
    return decide(db, job, user, JobStatus.REJECTED)
