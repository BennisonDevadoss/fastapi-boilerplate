# FastAPI Boilerplate

Reusable backend starter: FastAPI, SQLModel (async), Alembic, PostgreSQL, Celery + Redis, uv and Ruff.

It ships with working auth (sign-up, sign-in, sign-out, change password), roles, and user management. Use them as the reference for your own features.

## Start a new project

1. Copy this folder without `.venv`, then run `git init`.
2. Change `name` and `description` in `pyproject.toml`, and `APP_NAME` in `.env.example`.
3. Run it:

```bash
make setup     # install, create .env.development with a generated JWT secret
make upgrade   # needs PostgreSQL, see DATABASE_URL in .env.development
make seed      # roles, plus an admin if FIRST_ADMIN_EMAIL/PASSWORD are set
make dev       # http://127.0.0.1:8000/docs
uv run pre-commit install
```

`make seed` is required: users cannot be created until the roles exist.

With Docker instead: `make setup && make docker-up`. This starts PostgreSQL, Redis, the API (which migrates and seeds on start) and the worker.

Run `make` to list every command.

## Structure

```
alembic/            Migrations
app/
  config/           Settings, database, models, logger, constants, Redis
  dependencies/     Auth guards and service dependencies
  exceptions/       HTTP exceptions and the error response format
  lib/              Pagination
  middlewares/      Request logging, trace IDs and security headers
  queries/          Filters for list endpoints
  queues/           Celery worker and tasks
  repositories/     Database access; flush, never commit
  routers/v1/       Endpoints; no business logic
  schemas/v1/       Request and response models
  seeders/          Idempotent seed data
  services/         Business logic; owns the transaction and commits
  utils/            Passwords, tokens, datetimes
tests/
```

A request goes router → service → repository.

## Add a feature

For a `Project` entity:

1. `app/config/models.py`: add `ProjectBase` and `Project(ProjectBase, AuditableMixin, table=True)`.
2. `make revision m="add projects"`, **review the generated file**, then `make upgrade`.
3. `app/schemas/v1/project_schema.py`: `ProjectCreateRequest`, `ProjectUpdateRequest`, `ProjectResponse`.
4. `app/repositories/project_repository.py`, exported from `app/repositories/__init__.py`.
5. `app/services/project_service.py`, exported from `app/services/__init__.py`.
6. `app/dependencies/services.py`: add `ProjectServiceDep`.
7. `app/routers/v1/project_router.py`, included in `app/routers/v1/router.py`.
8. `tests/test_project.py`.

## Conventions

- **Errors** always look like `{"errors": ["message"]}`. Raise the classes in `app/exceptions/custom_errors.py`.
- **IDs**: the API exposes `public_id` (UUID), never the integer `id`.
- **PATCH bodies** inherit from `PartialUpdateRequest`. Omitted fields are kept, and only those in `NULLABLE` accept null.
- **Path operation functions** need unique names: they become the operation IDs, and so the function names in generated clients (`make openapi`).
- **Deletes** are soft. Repositories must filter on `deleted_at`.
- **Datetimes** are timezone-aware UTC. Use `utc_now()`, and `UTCDatetime` for request fields.
- **Relationships** must be loaded explicitly (`selectinload`), because async code cannot lazy-load.
- **Blocking work** inside `async def` goes through `asyncify()`.
- **Tokens**: signing out or changing a password revokes every token of that user.

## Configuration

Settings come from environment variables, then from `.env.<ENVIRONMENT>` (default `development`). See `.env.example` and `app/config/settings.py`. Select another environment with `ENVIRONMENT=staging make run`.

With `ENVIRONMENT=production`, `/docs` and the OpenAPI schema are disabled.

## Tests

```bash
make test
```

Tests need PostgreSQL but not Redis. They use `postgresql://postgres:postgres@localhost:5432/app_test`, created on first run. Set `TEST_DATABASE_URL` to use another one; its name must end in `_test`. They also fail if a model changed without a migration.

## Background tasks

`make worker` runs Celery. `send_welcome_email_task` in `app/queues/tasks.py` is an example that logs instead of sending, and nothing enqueues it yet. A new queue must be added to `QUEUES`, and to the `-Q` option in the `Makefile` and `scripts/entrypoint.sh`.

## Not included

Email verification, password reset and rate limiting. Add rate limiting for `/v1/auth/*` before exposing the API publicly.
