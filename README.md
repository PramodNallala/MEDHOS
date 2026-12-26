# MEDHOS

**AI-Native Operating Layer for Educational Institutions**  
*People | Process | AI | Campuses — A Brighter Tomorrow.*  

Built by **404 Engineers**.

MEDHOS connects university operations, student academic records, skills development, projects and AI assistance in one secure platform.

## Product principles

- **Fast** — responsive workflows and efficient services.
- **Reliable** — dependable academic and financial records.
- **Efficient** — reduce repetitive work through automation.
- **Secure** — role-aware access, tenant isolation and auditability.
- **Unique** — actionable intelligence built around each institution.

## Current implementation

MEDHOS is under active development. The repository contains working foundations and selected modules; this is not yet a production-ready university platform.

### Backend foundations

- Global user identity and optional institution memberships.
- Institution, department, program, academic year, semester, section and student enrollment models.
- Faculty assignments, attendance sessions/records, correction workflow, examinations and results.
- Fee categories, structures, invoices, payments, allocations, receipts and reconciliation records.
- Global SkillMatrix course/catalog and assessment models, achievement tiers, notification preferences/events.
- Adaptive learning recommendation, pathway, leaderboard and assessment services.
- Password hashing, signed access-token authentication, institution-role authorization and audit event services.
- Authenticated student dashboard API for enrollment context, locked attendance, published results, fee invoices and payment history.

### Frontend

- Next.js 15, React 19 and TypeScript student portal.
- Responsive student sign-in and academic dashboard.
- Dashboard loads authenticated student data from the FastAPI API; it does not use bundled sample marks, attendance or fee amounts.
- SkillMatrix and JARVIS are identified as upcoming UI integration areas, not completed frontend features.

### Still under development

- Institution registration and public discovery foundation (pending-review workflow); institution selector in the student sign-in flow.
- Student timetable, calendar, notifications and assignment workflows.
- Complete SkillMatrix learner experience, coding IDE, JAM sessions and course content.
- Project collaboration and evaluation workflows.
- Career intelligence, ATS resume tools and mock interviews.
- JARVIS conversational AI, voice, retrieval and agent workflows.
- Production identity features (refresh-token rotation, MFA, email verification and password recovery).
- Payment gateway integration, notification providers/workers, observability and deployment hardening.

## Technology

| Layer | Technologies |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2 |
| Data | PostgreSQL, SQLAlchemy async, Alembic, pgvector |
| Frontend | Next.js 15, React 19, TypeScript |
| AI direction | OpenAI API, LangGraph, retrieval-augmented generation |
| Quality | pytest, HTTPX, Ruff, TypeScript production build |
| Delivery | Docker Compose, GitHub Actions |

## Repository layout

- `backend/` — API, models, migrations, services and tests.
- `frontend/` — Next.js student portal.
- `.github/workflows/ci.yml` — backend test and frontend build workflow.

## Local development

### Backend

See [backend setup](backend/README.md).

### Frontend

See [frontend setup](frontend/README.md).

## Quality status

A GitHub Actions workflow is configured to run backend tests and build the frontend on pushes and pull requests to `main`. A configured CI workflow is not evidence that a run has passed; check the repository Actions tab for the latest run status.

Database migrations and automated tests must be executed in a configured environment before any deployment. Review migration behavior against a disposable PostgreSQL database first.

## Version

**0.1.00 — early development**

## Team

**404 Engineers**

## License

No open-source license has been added. Unless and until a license is added, all rights are reserved by the copyright holder.
