# How the API works

For a reader who knows Node.js.

| Here | What it does | In Node you would use |
|---|---|---|
| FastAPI (`app/main.py`, `app/routes/`) | Web routes | Express or NestJS |
| Pydantic (`app/schemas.py`) | Checks data coming in and going out | Zod |
| SQLAlchemy (`app/models.py`) | Tables as classes | Prisma |
| Alembic (`migrations/`) | Database changes, in order | Prisma Migrate |
| `Depends(...)` | Gives a route what it needs | NestJS injection, or middleware |
| pytest (`tests/`) | Tests | Jest |
| uvicorn | Runs the app | the `node` server process |

## One request, start to end: approving a job

1. `POST /api/jobs/7/approve` reaches `approve_job` in `app/routes/jobs.py`.
2. `current_user` reads the sign-in cookie, checks its signature and expiry, and loads the user.
   If that fails, the reply is 401.
3. `find_open_job` looks for job 7 **inside the user's company** and locks the row.
   If it is missing or belongs to someone else, the reply is 404. If it is already decided, 409.
4. If any field is still marked unclear, the reply is 409 and names the fields.
5. Otherwise the job is marked approved, with who and when, and saved.

## Design choices

- **Argon2 for passwords:** slow on purpose, so a stolen database is hard to crack.
- **Cookie, not local storage:** `HttpOnly` means page scripts cannot read it.
- **`SameSite=Lax`:** other websites cannot make a signed-in browser send a POST here.
- **404 for another company's job:** a 403 would confirm that the job exists.
- **Row lock (`FOR UPDATE`):** two people cannot approve and reject the same job at once.
- **Unique email in the database:** a check in code alone could miss two sign-ups at the same moment.
- **Plain `def` routes, not `async`:** the database calls wait, so FastAPI runs them in threads.
- **Tests use real PostgreSQL:** they also prove that the migrations work.

## Known limits

- Signing out clears the cookie in that browser. A copied cookie works until it expires (8 hours).
- There is no limit on sign-in attempts yet. Add one before going live.
