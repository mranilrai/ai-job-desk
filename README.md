# AI job desk

A photo or PDF from a customer becomes a repair job, with a person approving each step.

**Status:** the API, the file reading and the dashboard (steps 1 to 3 of the [plan](docs/plan.md)) work
locally. The map still needs a Google Maps key, and nothing is deployed yet.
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

## Run the dashboard

Needs Node.js 24, with the API running.

```bash
cd web
npm install
cp .env.example .env.local
npm run dev
```

Open http://localhost:3100 and choose "Try the demo". Each visitor gets a private copy of the sample
jobs, which is deleted after a day.

## Read photos and PDFs

Add `ANTHROPIC_API_KEY` to `api/.env`. Then send a file to `POST /api/jobs/from-file`.
Each read costs money, so there is a daily limit (see `app/config.py`).

Measure the accuracy on the 30 made-up samples (this uses the real Claude and costs money):

```bash
cd api && .venv/bin/python -m evals.score
```

### Result on 2026-12-25

| Measure | Result |
|---|---|
| Fields right | 269 of 270 (99.6%) |
| Samples with every field right | 29 of 30 |
| Unclear fields flagged for a person | 15 of 15 |
| Wrong values | 0 |
| Middle reading time | 2.7 seconds |
| Cost of the run | about $0.43 for 30 files, from the tokens used |

The one miss was an extra flag: the customer did not know if the boiler or the thermostat was broken.

**Limits:** this is one run on 30 invented files made by a script, with clean handwriting fonts. Of the
270 fields, 52 were empty in the file, which is easier. Real photos will be harder. Details are in
[api/evals/result.json](api/evals/result.json).
