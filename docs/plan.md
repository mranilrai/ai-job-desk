# Plan

**Goal:** a repair company gets a photo or PDF from a customer. AI turns it into a job, plans the
visit, books it and shows it on a map. A person approves before anything is booked.

**Stack:** FastAPI, PostgreSQL, Claude API, Google Calendar API, Google Maps, Docker, AWS (ECS,
S3), GitHub Actions, Next.js and TypeScript for the dashboard.

## Build order

| # | Build | Done when |
|---|---|---|
| 1 | **Jobs API and sign-in:** FastAPI, PostgreSQL, tests, Docker, deployed on AWS | The API is live and tests run on every push |
| 2 | **Photo or PDF to job record:** Claude reads the file into fixed fields; unclear ones are flagged | 30 made-up sample files are scored and the accuracy is written down |
| 3 | **Dashboard:** job list, review and approve screen, map with pins | A stranger can use the demo with sample data |
| 4 | **Booking:** free slots, time zones, no double booking, changes synced from Google Calendar | A visit booked in the app appears in Google Calendar, and a change there comes back |
| 5 | **Two agents:** one plans the visit, one checks it against the rules and can reject it | Both agents' steps are logged, and the checker catches planted mistakes |
| 6 | **Search past jobs by meaning:** "same boiler fault as last month" | The search returns the right past job on a test set |

The first version is steps 1 to 3.

## Rules

- **Sample data only.** No real customer files or addresses in the demo.
- **Numbers come from measurements** (accuracy, response time), never guesses.
