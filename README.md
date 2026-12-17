# Mini Parcel & Status Tracker

Record parcels and move them through a delivery workflow.

**Stack:** FastAPI · PostgreSQL · Redis · React + TypeScript (Vite) · Docker Compose

## Quick start

Requires Docker with Compose v2.

```bash
docker compose up --build
```

| | URL |
|---|---|
| Web app | http://localhost:3000 |
| API docs (Swagger) | http://localhost:8000/docs |

No `.env` file is needed: Compose falls back to the defaults listed in `.env.example`. To change them, copy it to `.env` and edit.

The database starts with 25 sample parcels. `db/schema.sql` only runs on an empty volume, so to reset the data:

```bash
docker compose down -v
```

## Running the tests

With Docker only:

```bash
docker compose run --rm backend python -m pytest
```

Or locally with Python 3.14:

```bash
cd backend
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt   # Windows: .venv\Scripts\pip
.venv/bin/python -m pytest
```

37 tests. They need no running services: Postgres is replaced by an in-memory fake and Redis by fakeredis.

- `tests/test_domain.py` tries every pair of statuses. The 5 allowed transitions pass and the other 20 are rejected: skipping a step, going back, cancelling after SHIPPED, leaving a final status, and "changing" to the same status. It also checks the error message.
- `tests/test_api.py` covers: a new parcel starts as PENDING, a blank field returns 422, a duplicate tracking number returns 409, an unknown id returns 404, an invalid transition returns 409, the cache is hit, the cache is invalidated on update, and reads fall back to Postgres when Redis is down.

## API

| Method | Path | Notes |
|---|---|---|
| `POST` | `/parcels` | Body: `tracking_number`, `sender_name`, `receiver_name`, `destination` (required, trimmed, not blank). Always starts as `PENDING`. **201** · **409** duplicate tracking number · **422** |
| `GET` | `/parcels?status=&page=1&page_size=10` | Newest first, optional status filter, `page_size` ≤ 100. Returns `{items, total}` |
| `GET` | `/parcels/{id}` | Cached in Redis. **404** if missing |
| `PATCH` | `/parcels/{id}/status` | Body: `{"status": "PACKED"}`. **409** if the transition is not allowed · **404** |

Every parcel in a response includes `allowed_next_statuses`. Errors use FastAPI's `{"detail": ...}`, for example:

```json
{"detail": "Cannot change status from PENDING to SHIPPED. Allowed: PACKED, CANCELLED"}
```

## Status workflow

```
PENDING ───► PACKED ───► SHIPPED ───► DELIVERED
   │            │
   └─────┬──────┘
         ▼
     CANCELLED
```

DELIVERED and CANCELLED are final. The whole workflow is the `TRANSITIONS` table in `backend/app/domain.py`. The API enforces it, and the UI builds its buttons from `allowed_next_statuses`, so changing a rule means editing that table and nothing else.

## Project structure

```
db/schema.sql              table and sample data, run by Postgres on first start
backend/app/
  main.py                  app, DB pool lifespan, domain error → HTTP status mapping
  api.py                   HTTP routes: parse the request, call the service
  service.py               use cases: rules, transactions, cache
  domain.py                statuses, transition table, domain errors (pure Python)
  repository.py            SQL with psycopg 3, the only module that talks to Postgres
  cache.py                 the only module that talks to Redis
  schemas.py               request and response models (Pydantic)
  config.py                environment variables
backend/tests/
frontend/src/
  api.ts                   types and fetch calls, the only module that knows URLs
  App.tsx                  page state: filter, page, reloads, toasts
  ParcelTable.tsx          table and status buttons
  CreateParcelForm.tsx     new parcel form
```

## Design notes

- **Layers.** Requests flow `api → service → repository`, and the rules live in `domain.py`. Domain errors (`ParcelNotFound`, `DuplicateTrackingNumber`, `InvalidStatusTransition`) know nothing about HTTP; `main.py` maps them to 404 and 409 in one place.
- **Concurrent status changes.** The update reads the row with `SELECT … FOR UPDATE`, checks the transition and writes, all in one transaction. Ten parallel `PENDING → PACKED` requests return one 200 and nine 409s.
- **Duplicate tracking numbers** are caught by the `UNIQUE` constraint rather than a check before the insert, so two simultaneous creates can't both succeed.
- **Cache-aside.** `GET /parcels/{id}` reads the Redis key `parcel:{id}` first. On a miss it reads Postgres and fills the cache (TTL 300 s). A status change deletes the key after its transaction commits. Redis errors are logged and treated as a miss, so a Redis outage makes reads slower but never makes them fail. Only the detail endpoint is cached: caching list pages would mean invalidating every page a parcel appears on.
- **Connection pool.** Database connections come from a pool, so a cache hit doesn't pay for a new connection.
- **Frontend.** The browser calls same-origin `/api`, which Vite proxies to the backend, so no CORS setup is needed.

### Deliberate simplifications

These keep the project small for its scope. Each has a clear upgrade path.

- **Raw SQL and an init script** instead of an ORM and migrations: there are four queries and one table. A schema change needs `docker compose down -v`; add Alembic once there is data to keep.
- **No index on `status` yet.** Add one on `(status, id)` when the table grows.
- **A small cache race remains.** A read that started before a status change commits can still cache the old row; the 300 s TTL limits how long that lasts.
- **`vite preview` serves the frontend.** Put nginx in front for real traffic.
- **Test dependencies ship in the backend image** so the tests run with a single Docker command.

## Frontend development

```bash
docker compose up -d --build backend
cd frontend
npm ci
npm run dev        # http://localhost:5173, proxies /api to localhost:8000
```
