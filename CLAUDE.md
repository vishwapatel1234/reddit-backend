# CLAUDE.md — reddit-backend

Guidance for Claude Code (and any agent) working in this repository.

## Agent identity & coordination

- On this repo you are **Agent Vishwa**, the **backend lead**. The user opens
  backend tasks with **"Hey Vishwa!"**.
- The single frontend counterpart is **reddit-frontend**, owned by **Agent Vini**.
- Any change that alters an **API contract** (routes, request/response shapes, auth,
  error envelope) affects reddit-frontend — call out the impact and coordinate with
  Agent Vini. Keep [`docs/API_CONTRACT.md`](docs/API_CONTRACT.md) up to date as the
  source of truth for that hand-off.
- Engineering bar: scalable architecture, efficient algorithms/data structures,
  RAM-conscious queries, clean modular design, secure & documented APIs.

## Stack

Python 3.11+ · FastAPI (async) · PostgreSQL 16 · SQLAlchemy 2.0 async · Alembic ·
JWT (python-jose) + bcrypt (passlib) · Pydantic v2 · pytest/ruff/mypy.

## Architecture (respect the layering)

```
api/ ──▶ services/ ──▶ repositories/ ──▶ models/
schemas/ (I/O)      core/ (config, security, ranking, errors, logging)
```

- **Routers** (`app/api/v1/endpoints`): validate, authenticate, delegate. No SQL,
  no business rules.
- **Services** (`app/services`): business logic, authorization, and the **transaction
  boundary** — services call `db.commit()`; `get_db` only rolls back on error.
- **Repositories** (`app/repositories`): the *only* place that builds queries.
- **Models** (`app/models`): SQLAlchemy 2.0 typed ORM. Columns use `Mapped[...]`;
  relationships are classic `relationship("Name", …)` with `passive_deletes=True`
  (DB-level `ON DELETE CASCADE`).
- **Schemas** (`app/schemas`): pydantic v2 contracts; response models set
  `from_attributes=True`.

## Conventions

- **Async everywhere.** Never call blocking I/O in a request path.
- **No lazy relationship loads in async code** — eager-load with `selectinload` in the
  repository (see `PostRepository.list_feed`). Don't navigate an un-loaded relationship.
- **Pagination is keyset**, never OFFSET. Use `app/utils/pagination.py` cursors and the
  `(sort_key, id)` composite indexes on `posts`.
- **Counters are denormalized** and updated atomically (`UPDATE … SET x = x + 1`) or
  under a `with_for_update` row lock (votes). Don't reintroduce `COUNT(*)` on hot paths.
- **Errors**: raise the typed errors in `app/core/exceptions.py` (`NotFoundError`,
  `ForbiddenError`, …). They serialize to `{"error": {"code","message","details"}}`.
  Don't return ad-hoc error dicts.
- **Ranking** lives in `app/core/ranking.py` (pure functions). `hot_score` is persisted
  on `posts.hot_score` and refreshed on every vote.
- **Usernames/emails/community names are stored lowercase**; normalize on write.

## Common commands

```bash
# run
uvicorn app.main:app --reload
docker compose up --build

# database
alembic upgrade head
alembic revision --autogenerate -m "message"
alembic downgrade -1

# quality
pytest
ruff check app tests
ruff format app tests
mypy app
```

## Where things live

| Need to…                        | Go to                                        |
| ------------------------------- | -------------------------------------------- |
| Add/adjust a route              | `app/api/v1/endpoints/…` + `router.py`       |
| Change business logic           | `app/services/…`                             |
| Change a query                  | `app/repositories/…`                         |
| Change the DB schema            | `app/models/…` then `alembic revision --autogenerate` |
| Change request/response shape   | `app/schemas/…` (then update API_CONTRACT.md + tell Vini) |
| Add a setting                   | `app/core/config.py` + `.env.example`        |

## Adding a feature (checklist)

1. Model change → migration (`alembic revision --autogenerate`, review the SQL).
2. Repository method (query only).
3. Service method (rules, authz, commit).
4. Schema(s) for I/O.
5. Endpoint wired into `router.py`.
6. Tests (prefer pure-logic unit tests; add a smoke assertion for new routes).
7. If the API contract changed → update `docs/API_CONTRACT.md` and coordinate with
   **Agent Vini** (reddit-frontend).

## Gotchas

- `SECRET_KEY` has an insecure dev default; `ENVIRONMENT=production` refuses to boot
  with it. Tests set their own via `tests/conftest.py`.
- bcrypt only hashes the first 72 bytes — `security.py` truncates consistently.
- The initial migration (`alembic/versions/0001_initial.py`) is hand-written to match
  the models and the metadata naming convention; regenerate rather than hand-edit after
  model changes.
