# Reddit Backend

Async **FastAPI** backend for the Reddit-clone demo app (serving both B2B and B2C
use cases). Built to a production engineering bar: clean layered architecture,
efficient data structures/algorithms, RAM-conscious query patterns, secure JWT
auth, and fully documented APIs.

> Backend lead: **Agent Vishwa**. Frontend counterpart: **reddit-frontend**
> (owned by **Agent Vini**). API-contract changes are coordinated with Vini — see
> [`docs/API_CONTRACT.md`](docs/API_CONTRACT.md).

---

## Tech stack

| Concern     | Choice                                             |
| ----------- | -------------------------------------------------- |
| Language    | Python 3.11+                                       |
| Framework   | FastAPI (fully async)                              |
| Database    | PostgreSQL 16                                      |
| ORM         | SQLAlchemy 2.0 (async, typed `Mapped[...]`)        |
| Migrations  | Alembic (async env)                                |
| Auth        | JWT (python-jose) access+refresh, bcrypt (passlib) |
| Validation  | Pydantic v2 / pydantic-settings                    |
| Tests/Lint  | pytest, ruff, mypy                                 |

## Features

- **Auth** — register, login (username *or* email), JWT access + refresh, `/users/me`.
- **Communities** ("subreddits") — create, search, join/leave, roles (owner/mod/member).
- **Posts** — text & link posts, per-community and global feeds with `hot` / `new` /
  `top` sorting, edit, moderation (lock/pin), soft-delete.
- **Comments** — threaded/nested replies, single-query O(n) tree assembly, soft-delete.
- **Votes** — up/down/clear on posts and comments, race-safe denormalized tallies,
  author karma, and Reddit-style "hot" ranking.

## Architecture

A strict, one-directional dependency flow keeps concerns isolated and testable:

```
HTTP  ─▶  api/ (routers, deps)
          └─▶ services/ (business logic, authz, transactions)
                 └─▶ repositories/ (data access, queries)
                        └─▶ models/ (SQLAlchemy ORM)
schemas/ (pydantic I/O contracts)   core/ (config, security, ranking, errors)
```

- **Routers** validate input, resolve auth, and call a service. No SQL here.
- **Services** own business rules, authorization, and the transaction boundary.
- **Repositories** are the only place that builds queries.
- **Core** holds cross-cutting concerns (settings, JWT/bcrypt, ranking, error envelope).

### Performance & correctness notes

- **Keyset (cursor) pagination** everywhere — `(sort_key, id) < (last_key, last_id)`
  against composite indexes, so page *N* costs the same as page 1 (no OFFSET scans).
- **Denormalized counters** (`score`, `comment_count`, `member_count`, `karma`) are
  read on hot paths so feeds never run `COUNT(*)`.
- **Precomputed `hot_score`** is stored and indexed, so the hot feed is a single
  `ORDER BY` rather than ranking rows in Python per request.
- **Race-safe votes** — the target row is locked (`SELECT … FOR UPDATE`) while its
  tallies mutate; counters update atomically and never drift under concurrency.
- **O(n) comment trees** — a thread is fetched in one indexed query and assembled
  with a hash map in a single pass.
- **DB-level integrity** — partial unique indexes enforce one vote per user/target;
  check constraints enforce `value ∈ {-1,1}` and exactly one vote target.
- **Batched viewer annotations** — a page's "my vote" state is fetched in one query,
  not per-row.

## Project layout

```
app/
├── main.py               # app factory, middleware, lifespan
├── core/                 # config, security, logging, exceptions, ranking
├── db/                   # base, async engine/session
├── models/               # SQLAlchemy ORM models
├── schemas/              # pydantic request/response models
├── repositories/         # data-access layer
├── services/             # business logic
├── api/
│   ├── deps.py           # DB session + auth dependencies
│   └── v1/               # versioned routers & endpoints
└── utils/                # pagination cursors
alembic/                  # migration env + versions
tests/                    # unit + smoke tests
docs/API_CONTRACT.md      # endpoint contract for reddit-frontend
```

## Quickstart (Docker)

```bash
cp .env.example .env          # then set a strong SECRET_KEY
docker compose up --build     # starts Postgres, runs migrations, serves API
```

- API:  http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Local development

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                                # set SECRET_KEY; point POSTGRES_* at your DB

alembic upgrade head                                # apply migrations
uvicorn app.main:app --reload                       # run with autoreload
```

Generate a strong secret: `python -c "import secrets; print(secrets.token_urlsafe(64))"`

## Migrations

```bash
alembic upgrade head                    # apply
alembic downgrade -1                    # roll back one
alembic revision --autogenerate -m "…"  # create a new migration after model changes
```

## Testing & quality

```bash
pytest              # unit + app smoke tests
ruff check app tests
mypy app
```

The pure-logic tests (ranking, cursors, security, vote math) run without a database;
the smoke tests boot the app and assert the OpenAPI surface and auth guard.

## Configuration

All settings come from the environment / `.env` (see `.env.example`). Key variables:
`SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`,
`POSTGRES_*`, `BACKEND_CORS_ORIGINS`, and the `DB_*` engine-pool knobs. In
`production` the app refuses to start with the insecure default secret.

## API at a glance

Base prefix: `/api/v1`. Full contract in [`docs/API_CONTRACT.md`](docs/API_CONTRACT.md).

| Area        | Endpoints                                                            |
| ----------- | ------------------------------------------------------------------- |
| Auth        | `POST /auth/register` · `POST /auth/login` · `POST /auth/refresh`   |
| Users       | `GET/PATCH /users/me` · `GET /users/{username}` · `…/{username}/posts` |
| Communities | `POST/GET /communities` · `GET/PATCH /communities/{name}` · `join`/`leave` |
| Posts       | `GET /posts` · `POST /communities/{name}/posts` · `GET/PATCH/DELETE /posts/{id}` |
| Comments    | `GET/POST /posts/{id}/comments` · `PATCH/DELETE /comments/{id}`     |
| Votes       | `POST /posts/{id}/vote` · `POST /comments/{id}/vote`               |
| Health      | `GET /health/live` · `GET /health/ready`                            |
