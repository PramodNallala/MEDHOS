# MEDHOS Architecture — Initial Draft

## Architecture approach

Start as a modular monolith: one deployable backend with clearly separated domain modules. This keeps the first release understandable and maintainable while leaving room for future service extraction.

## Initial repository layout

- `backend/`: FastAPI application and automated tests.
- `frontend/`: Next.js web application.
- `docs/`: product and engineering documentation.
- `docker-compose.yml`: local PostgreSQL development dependency.

## Proposed backend domains

1. Identity and access management
2. Institutions and onboarding
3. Students and profiles
4. Academic structure
5. Attendance
6. Fees and payments
7. Examinations and results
8. Skills and career development
9. Notifications
10. JARVIS AI assistant
11. Analytics and audit

## Data safety principles

- PostgreSQL is the source of truth for academic and financial records.
- Use migrations for schema changes.
- Enforce institution-level tenant isolation and role-based access.
- Record auditable changes to sensitive records.
- Never commit credentials, student personal data, or production data.

## Status

This document is an initial design direction, not a claim that all listed modules are implemented.
