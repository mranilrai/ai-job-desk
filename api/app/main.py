"""The API. Run locally: uvicorn app.main:app --reload"""

from typing import Annotated

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import get_db
from app.routes import auth, files, jobs

app = FastAPI(title="AI job desk")
app.include_router(auth.router)
app.include_router(jobs.router)
app.include_router(files.router)


@app.get("/api/health")
def health(db: Annotated[Session, Depends(get_db)]) -> dict[str, str]:
    """Used by the host to check that the app and its database are up."""
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
