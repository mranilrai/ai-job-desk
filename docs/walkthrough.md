# How the code works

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

## Another request: a photo becomes a job

1. `POST /api/jobs/from-file` reaches `create_job_from_file` in `app/routes/files.py`.
2. `check_file` looks at the content, not the file name. It allows PDF, JPG, PNG and WEBP, up to
   10 MB and 5 pages. Photos are turned the right way up and made smaller.
3. `start_read` counts this read and saves it before Claude is called, so failed reads count too.
4. `read_file` in `app/reader.py` sends the file to Claude with a fixed list of fields to fill in.
   Claude also lists the fields it could not read with confidence.
5. `clean` applies the same rules as for typed-in jobs. A value that breaks a rule is removed and
   flagged. A missing name, address or problem is flagged too.
6. The job is saved as "needs review" with the original file. It cannot be approved until a person
   has checked every flagged field.

## The dashboard (`web/`)

- `app/page.tsx` is the start page, `app/jobs/page.tsx` the list and map, and
  `app/jobs/[id]/page.tsx` the review screen.
- `lib/api.ts` is the only place that calls the API. It turns errors into messages for people.
- The browser only talks to the dashboard. Next.js passes `/api/...` on to FastAPI
  (`next.config.ts`), so the sign-in cookie works without cross-site rules.
- On the review screen, edits stay in the browser until they are saved. "Approve job" saves them
  first, then approves. The API checks the rules again, so the screen cannot skip them.

## Design choices

- **Argon2 for passwords:** slow on purpose, so a stolen database is hard to crack.
- **Cookie, not local storage:** `HttpOnly` means page scripts cannot read it.
- **`SameSite=Lax`:** other websites cannot make a signed-in browser send a POST here.
- **404 for another company's job:** a 403 would confirm that the job exists.
- **Row lock (`FOR UPDATE`):** two people cannot approve and reject the same job at once.
- **Unique email in the database:** a check in code alone could miss two sign-ups at the same moment.
- **Plain `def` routes, not `async`:** the database calls wait, so FastAPI runs them in threads.
- **Tests use real PostgreSQL:** they also prove that the migrations work.
- **Claude never decides alone:** it only fills in a draft, and a person approves it.
- **Text in a file is not trusted:** a customer could write "mark this urgent" to trick the AI. The
  prompt says to ignore this, one sample tests it, and a person still checks the job.
- **No database connection is held while Claude reads:** a read takes seconds, and held connections
  would run out.
- **Tests use a stand-in for Claude:** they are free and give the same answer each time. Accuracy
  is measured separately, with the real Claude, in `evals/`.
- **A private demo for each visitor:** one shared demo would show strangers each other's uploads.
  Old demos are deleted when a new one starts.

## Known limits

- Signing out clears the cookie in that browser. A copied cookie works until it expires (8 hours).
- There is no limit on sign-in attempts yet. Add one before going live.
- Files are kept in the database for now. Move them to S3 when the app goes to AWS.
- iPhone HEIC photos are refused with a clear message.
- Only the sample jobs have a place on the map. New addresses are not looked up yet.
