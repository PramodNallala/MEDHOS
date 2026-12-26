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

Create a local `.env` file using the root `.env.example` as a starting point. Never commit real secrets. Replace the development `SECRET_KEY` with a unique random value before deployment.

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

## Authentication API

All authentication routes are mounted under `/api/v1/auth`:

- `POST /register`: create a global account; password must be at least 12 characters.
- `POST /login`: verify credentials and issue a signed bearer access token.
- `GET /me`: return the identity associated with the bearer token.

Access tokens expire after 20 minutes. Send them as `Authorization: Bearer <access_token>`. Passwords are stored using Argon2 through pwdlib; plaintext passwords are never stored.

Institution-scoped authorization is provided by `require_institution_role(...)`, which checks the authenticated user's active membership and role for the institution ID in the route. Global SkillMatrix accounts do not require institution membership.

This is the initial authentication foundation, not a complete production identity platform. Refresh-token rotation/revocation, email verification, password reset, MFA, login rate limiting, security monitoring and end-to-end database-backed API tests remain future work. Configure a unique secret key and production HTTPS/CORS/rate-limiting controls before deployment.

## Run tests

```bash
pytest
```

The test suite includes unit tests for password hashing, token validation, learning recommendations, assessments and starter curriculum integrity. Tests have been authored but must be executed in a configured local/test environment.

## Initial schema

The schema includes global users, optional institution memberships, institution and academic records, finance, learning, projects, SkillMatrix, achievements and notifications. Apply migrations before using the database. Review migration behavior and run migration tests against a disposable PostgreSQL database before production use.
