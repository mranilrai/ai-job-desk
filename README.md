# AI job desk

A photo or PDF from a customer becomes a repair job, with a person approving each step.

**Status:** steps 1 and 2 of the [plan](docs/plan.md) are built and tested locally. Nothing is deployed
yet, and the accuracy of step 2 has not been measured yet.
How the code works: [docs/walkthrough.md](docs/walkthrough.md).

## Run the API

Needs Python 3.14 and Docker.

```bash
docker run -d --name ai-job-desk-db -p 127.0.0.1:5433:5432 \
  -e POSTGRES_USER=jobdesk -e POSTGRES_PASSWORD=jobdesk postgres:17-alpine
docker exec ai-job-desk-db createdb -U jobdesk jobdesk_test

cd api
python3.14 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env          # then fill in JWT_SECRET
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload
```

Try it at http://localhost:8000/docs. Run the tests with `.venv/bin/pytest`.

## Read photos and PDFs

Add `ANTHROPIC_API_KEY` to `api/.env`. Then send a file to `POST /api/jobs/from-file`.
Each read costs money, so there is a daily limit (see `app/config.py`).

Measure the accuracy on the 30 made-up samples (this uses the real Claude and costs money):

```bash
cd api && .venv/bin/python -m evals.score
```
