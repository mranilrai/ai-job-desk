"""Turn an uploaded photo or PDF into a job, and show the original file again."""

import logging
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException, Response, UploadFile
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app import reader
from app.config import settings
from app.models import FileRead, Job, JobFile
from app.routes.jobs import Db, SignedIn, find_job
from app.schemas import JobOut
from app.uploads import MAX_BYTES, BadFile, check_file

router = APIRouter(prefix="/api/jobs", tags=["files"])
log = logging.getLogger(__name__)


def start_read(db: Session, company_id: int, my_limit: int) -> FileRead:
    """Counts this read before it happens, so failed reads count too."""
    # One at a time here, so uploads at the same moment cannot slip past the limit.
    db.execute(text("SELECT pg_advisory_xact_lock(1)"))
    recent = FileRead.created_at > datetime.now(UTC) - timedelta(hours=24)
    total = db.scalar(select(func.count(FileRead.id)).where(recent))
    mine = db.scalar(
        select(func.count(FileRead.id)).where(recent, FileRead.company_id == company_id)
    )
    if mine >= my_limit or total >= settings.daily_reads_total:
        raise HTTPException(429, "Today's limit for reading files is reached.")
    read = FileRead(company_id=company_id)
    db.add(read)
    db.commit()  # also frees the database while Claude is reading
    return read


@router.post("/from-file", status_code=201, response_model=JobOut)
def create_job_from_file(file: UploadFile, user: SignedIn, db: Db) -> Job:
    try:
        checked = check_file(file.file.read(MAX_BYTES + 1))
    except BadFile as error:
        raise HTTPException(422, str(error)) from None
    if settings.anthropic_api_key is None:
        raise HTTPException(503, "Reading files is not set up. Add a Claude API key.")

    demo = user.company.is_demo
    limit = settings.daily_reads_per_demo if demo else settings.daily_reads_per_company
    read = start_read(db, user.company_id, limit)
    problem = None
    try:
        result = reader.read_file(checked.claude_block)
    except reader.ReaderNotSetUp:
        read.outcome = "not_set_up"
        problem = HTTPException(503, "The Claude API key does not work.")
    except reader.ReaderUnavailable:
        read.outcome = "unavailable"
        problem = HTTPException(502, "Reading is not available now. Try again soon.")
    except reader.CannotRead:
        read.outcome = "cannot_read"
        problem = HTTPException(422, "This file could not be read. Add the job by hand.")
    if problem:
        log.warning("File read %s failed: %s", read.id, read.outcome)
        db.commit()
        raise problem

    read.outcome = "ok"
    read.model = result.model
    read.input_tokens = result.input_tokens
    read.output_tokens = result.output_tokens
    job = Job(company_id=user.company_id, **result.job.model_dump())
    db.add(job)
    db.flush()  # gives the job its id
    name = (file.filename or "file").replace("\x00", "")[-255:]
    db.add(
        JobFile(
            job_id=job.id, filename=name, media_type=checked.media_type, data=checked.data
        )
    )
    db.commit()
    return job


@router.get("/{job_id}/file")
def get_file(job_id: int, user: SignedIn, db: Db) -> Response:
    job = find_job(db, user, job_id)
    stored = db.get(JobFile, job.id)
    if stored is None:
        raise HTTPException(404, "This job has no file.")
    return Response(
        stored.data,
        media_type=stored.media_type,
        # The browser must treat it as the type we checked, never as a web page.
        headers={
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )
