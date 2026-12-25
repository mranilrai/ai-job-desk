# AI job desk

A photo or PDF from a customer becomes a repair job, with a person approving each step.

**Status:** step 1 of the [plan](docs/plan.md) is built and tested locally. It is not deployed yet.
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
