# MEDHOS Backend

## Requirements

- Python 3.12+
- Docker Desktop with Docker Compose

## Local database

From the repository root:

```bash
docker compose up -d db
```

The local PostgreSQL service uses the `pgvector/pgvector:pg17` image. The initial migration enables the `vector` extension.

## Python environment

From the `backend` directory:

```bash
python -m venv .venv
```

Activate the environment, then install the backend and development dependencies:

```bash
python -m pip install -e ".[dev]"
```

Create a local `.env` file using the root `.env.example` as a starting point. Never commit real secrets.

## Database migrations

From the `backend` directory:

```bash
alembic upgrade head
```

To inspect the current migration:

```bash
alembic current
```

## Run the API

From the `backend` directory:

```bash
uvicorn app.main:app --reload
```

The API is available at `http://localhost:8000`; interactive API documentation is at `http://localhost:8000/docs`.

## Run tests

```bash
pytest
```

## Initial schema

The first migration creates:

- `institutions`: institution tenant records.
- `users`: institution-scoped accounts.
- `audit_logs`: timestamped institutional audit events.

The schema is an initial foundation. Authentication, tenant-aware query enforcement, and production-grade audit immutability must be implemented and tested before production use.
