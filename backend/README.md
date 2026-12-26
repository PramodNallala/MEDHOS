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

## Institution authorization and audit trail

Institution-scoped routes can use `require_institution_role("principal", "chairman")`. The dependency verifies the bearer-authenticated user has an active membership for the institution ID in the route and an allowed role. Global learning accounts remain independent of institution membership.

The audit service exposes `record_audit_event(...)` for institutional operations. It strips credential-like keys from metadata and writes events to the existing `audit_logs` table. The read endpoint is `GET /api/v1/institutions/{institution_id}/audit-logs?limit=50&offset=0`; only active `chairman`, `principal`, or `auditor` memberships can read that institution's events. Call the audit writer from the same database transaction as the business operation so the record commits or rolls back with it.

The audit table is not yet database-enforced append-only, and not every business operation is automatically audited. Production hardening still requires restricted database privileges, tamper-evident retention/export, and audited integration across fees, attendance, examinations, membership and account administration.

## Student academic dashboard

The authenticated self-service endpoint is:

`GET /api/v1/students/me/dashboard?institution_id=<institution-uuid>`

It returns the signed-in user's active student enrollment context, attendance totals and subject-wise attendance, published examination results, fee invoices, recent payments/receipts, and outstanding fee balance. The service resolves the student profile from the authenticated user; clients cannot pass another student's ID. Every academic/finance query is scoped to that student's enrollment and the requested institution. Attendance includes only locked sessions; late is counted as attended and excused sessions are excluded from the percentage denominator. Unpublished results and draft/void/cancelled invoices are not exposed.

If a user has no active enrollment for the institution, the endpoint returns 404. Multiple active enrollments for the same user/institution return 409 until institution data is corrected. If outstanding invoices contain more than one currency, the aggregate amount is set to zero and currency is reported as `MULTI` rather than adding unlike currencies.

## Institution onboarding and review

- `GET /api/v1/institutions` returns a paginated public directory of active institutions.
- `POST /api/v1/institutions/register` requires a bearer access token and submits an institution for platform review.
- New institutions use `pending_review`; the submitting user's `institution_admin` membership remains `pending`.
- `GET /api/v1/institutions/pending-review` returns the protected, oldest-first review queue for platform administrators.
- `POST /api/v1/institutions/{institution_id}/review` accepts `{"decision":"approve"|"reject","reason":"..." }`. It requires the authenticated user's email to be in `PLATFORM_ADMIN_EMAILS`.
- Approval changes the institution to `active` and activates its initial administrator membership in the same database transaction. Rejection changes both statuses to `rejected`.
- Every review writes an audit event in the same transaction. Only a pending institution can be reviewed; repeated decisions return a conflict.
- Configure `PLATFORM_ADMIN_EMAILS=ops@example.org,security@example.org` in the server environment. If the allowlist is empty, platform review actions are denied to everyone.
- Institution metadata includes location, website, contact email, optional logo URL and JSON branding tokens. Actual image storage/upload and an admin review dashboard are not implemented yet.

## Run tests

```bash
pytest
```

The test suite includes unit tests for password hashing, token validation, learning recommendations, assessments, starter curriculum integrity and dashboard calculations. Tests must be executed in a configured local/test environment.

## Initial schema

The schema includes global users, optional institution memberships, institution and academic records, finance, learning, projects, SkillMatrix, achievements and notifications. Apply migrations before using the database. Review migration behavior and run migration tests against a disposable PostgreSQL database before production use.


## Academic structure builder

The authenticated institution setup API is mounted under `/api/v1/institutions/{institution_id}/academic-structure`. Only active memberships with `institution_admin`, `chairman`, or `principal` roles can manage it.

Available endpoints (all require a bearer access token):

- `POST/GET /departments`: create and list institution departments.
- `POST/GET /programs`: create and list programs under departments.
- `POST/GET /academic-years`: create and list institution academic years.
- `POST/GET /semesters`: create and list semesters for a program and academic year.
- `POST/GET /sections`: create and list sections under semesters, with optional capacity.

The service verifies that the institution is active and that every referenced department, program, academic year and semester belongs to the institution in the URL. This prevents cross-institution references through the API. Database unique constraints provide duplicate-code/name protection. The builder currently supports create/list operations; edit/archive workflows, bulk CSV import, timetable setup and a complete visual academic-structure wizard remain future work. Subject catalog create/list endpoints are now available under /subjects.


## Independent MEDHOS dashboards and sign-in experiences

MEDHOS exposes five separate dashboard entry points. Each is designed for a different person and has its own sign-in route, navigation and authorized workflows:

- `/faculty` — Faculty dashboard and teaching operations.
- `/hod` — HOD dashboard and assigned-department oversight.
- `/principal` — Principal dashboard and institution-wide oversight.
- `/chairman` — Chairman dashboard and strategic institution oversight.
- `/admin` — platform administrator control center, separate from institution leadership.
- `/portals` — directory linking to the four institutional staff sign-ins and platform Admin sign-in.

Faculty, HOD, Principal and Chairman authenticate with their MEDHOS account. `GET /api/v1/auth/me/access` returns active institution memberships, and the backend authorizes each institution operation from the signed-in identity and membership; the selected URL is not itself permission. Admin uses the same credential-verification endpoint but platform operations are separately protected by `require_platform_admin` and the server-side `PLATFORM_ADMIN_EMAILS` allowlist. Admin currently includes the pending-institution review queue with approve/reject actions.

The four staff URLs currently use fixed-role entry experiences backed by the existing role-scoped staff API and workflows. The dashboard UI and API capabilities are still being expanded independently by role. The Admin control center is an initial platform-operations milestone; user governance, subscription controls, system health, security-event management and configuration workflows are not yet implemented. Shared sign-in infrastructure does not mean shared dashboards or shared permissions.


## Staff invitations and role provisioning

Institution staff invitations are managed under the authenticated institution scope:

- `POST /api/v1/institutions/{institution_id}/staff-invitations` creates a 7-day invitation for Faculty, HOD or Principal.
- `GET /api/v1/institutions/{institution_id}/staff-invitations` lists invitation status (never returns token hashes or raw tokens).
- `POST /api/v1/institutions/{institution_id}/staff-invitations/{invitation_id}/revoke` revokes a pending invitation.
- `POST /api/v1/staff-invitations/accept` accepts an invitation after the invitee signs in to the MEDHOS account matching the invited email.
- `POST /api/v1/platform/institutions/{institution_id}/chairman-invitations` provisions a Chairman invitation for an explicitly allowlisted platform administrator only.

Invitation tokens are random, single-use, expire after seven days, and only their SHA-256 hashes are stored. The creation response exposes the raw token once so an authorized administrator can deliver it manually. Email delivery is not integrated yet; the response explicitly reports `manual_delivery_required`. Existing institution memberships are not silently overwritten. Chairman role assignment is deliberately restricted to the platform-admin allowlist.


## Faculty directory and department leadership

The institution-scoped academic staff API is mounted under `/api/v1/institutions/{institution_id}`:

- `GET /faculty` lists faculty profiles (institution administrator, Chairman, Principal or HOD).
- `POST /faculty` creates a profile for an existing active user with an active Faculty or HOD membership. Employee numbers are unique per institution.
- `GET /faculty-assignments` lists teaching assignments.
- `POST /faculty-assignments` assigns a faculty profile to a subject, section and academic year. All referenced records are checked against the same institution.
- `GET /departments/{department_id}/head` reads the current HOD assignment.
- `POST /departments/{department_id}/head` assigns an active HOD membership with a faculty profile to the department.
- `POST /departments/{department_id}/head/end` ends the active assignment while preserving its history.

Only institution administrators, Chairman and Principal can create faculty profiles or assign/end department heads. HODs may read the faculty directory and teaching assignments. A PostgreSQL partial unique index permits at most one active HOD assignment per department. Faculty teaching assignments are versioned by academic year.

Frontend workspaces:
- `/institution/staff` — staff invitations.
- `/institution/academic-staff` — faculty profiles and HOD assignment management.
- Chairman and Principal workspaces link to these administration pages.

The API currently expects an already-created MEDHOS account and active Faculty/HOD membership before a faculty profile can be created. User discovery by email and automated faculty assignment to subject/section combinations are follow-on work. These routes have not yet been validated against a live PostgreSQL database; apply migrations 0009–0011 and run integration tests before production use.


Additional teaching and mentorship routes:
- `POST /api/v1/institutions/{institution_id}/faculty-assignments` assigns a faculty profile to a subject, section and academic year. Assignment uniqueness includes the academic year, so next year's teaching load can be recorded independently.
- `GET /api/v1/institutions/{institution_id}/section-mentor-assignments` lists section mentor and class-in-charge assignments.
- `POST /api/v1/institutions/{institution_id}/sections/{section_id}/mentor-assignments` creates a mentor or class-in-charge assignment after institution-scope validation.
- `POST /api/v1/institutions/{institution_id}/section-mentor-assignments/{assignment_id}/end` ends an active assignment while retaining its history.

Database migrations 0010–0012 add department head history, year-aware faculty assignment uniqueness, and a partial unique index that permits one active mentor and one active class-in-charge per section/year. These migrations are committed but still require application and database integration testing.


- `GET /api/v1/institutions/{institution_id}/eligible-faculty-users?search={email-or-name}` returns only active Faculty/HOD memberships in the selected institution, allowing the admin UI to select an existing invited account without manually copying a user UUID.


## Subject catalog and faculty workload allocation

Subject catalog endpoints are nested under /api/v1/institutions/{institution_id}/academic-structure:
- POST /subjects creates a subject linked to a program in the same institution. Credits use decimal precision; supported types are theory, practical, lab, project and elective.
- GET /subjects lists the institution's subject catalog.

The academic staff workspace at /institution/academic-staff now includes subject creation and a faculty workload allocation form. The allocation records a faculty profile, subject, section, academic year and assignment type (subject faculty, lab faculty or class in-charge). The API validates that the referenced faculty profile, subject, section and academic year belong to the institution. This is an allocation record, not yet a timetable: period/day scheduling, clash detection and faculty workload limits remain to be implemented.


## Timetable scheduling

Timetable routes are mounted under /api/v1/institutions/{institution_id}/timetable:
- GET /slots lists periods and supports academic_year_id, section_id and faculty_profile_id filters.
- POST /slots creates a scheduled period. The service verifies that the section, academic year, subject and faculty belong to the institution; the section belongs to the selected academic year; the subject belongs to the section's program; and the faculty member already has a teaching assignment for that subject/section/year.
- POST /slots/{slot_id}/cancel cancels a scheduled period without deleting its history.

The schedule checks for overlapping periods for the same faculty member, section and room. PostgreSQL partial unique indexes additionally prevent simultaneous active assignments to the same section slot, faculty slot or room slot. The academic staff workspace includes a weekly timetable form and schedule list. The current version uses a seven-day week and period numbers; advanced recurring-date calendars, substitutions, holidays, timetable optimisation and live database concurrency tests remain future work.


## Role-aware staff dashboards

Authenticated staff can load GET /api/v1/institutions/{institution_id}/staff/me/dashboard. The endpoint derives the caller's role from the active institution membership and never accepts a role selector from the client:
- Faculty receive their own teaching assignment, section, timetable-period and attendance-session counts.
- HODs receive aggregate counts only for departments where their own faculty profile has an active department-head assignment.
- Principals and chairmen receive institution-wide department, program, section, faculty, student, timetable and attendance-session counts.

The staff portal at /portals now loads these live aggregates after membership verification. Faculty dashboards also include the signed-in faculty member's scheduled weekly classes, with subject, section, period and room. The figures are operational summaries, not yet full analytics: attendance percentages, published-result trends, finance reporting, approval queues and JARVIS-generated insights are planned for later milestones.


## Faculty attendance workflow

Attendance routes are mounted under /api/v1/institutions/{institution_id}/attendance:
- GET /teaching-assignments returns only the authenticated faculty member's assigned subject, section and academic-year combinations.
- GET /sections/{section_id}/roster?subject_id=...&academic_year_id=... returns the active student roster only when the caller owns the matching teaching assignment.
- GET /sessions lists attendance sessions created by the caller.
- POST /sessions creates a draft for an assigned class, date and period. Future dates are rejected.
- POST /sessions/{session_id}/submit accepts one status per active student (present, absent, late or excused). The service rejects duplicate, missing or foreign student enrollments and locks the session after the complete roster is submitted.
- POST /sessions/{session_id}/cancel cancels an unsubmitted draft; locked attendance cannot be cancelled through this route.

The Faculty portal includes the attendance workflow; the API also permits HOD memberships when the HOD has a matching active faculty profile and teaching assignment. Attendance corrections, approvals, exports, parent notifications and database-backed concurrency tests remain future work. Attendance session creation, roster locking and draft cancellation write audit events in the same database transaction as the attendance change. The API uses the existing attendance tables from migration 0003; no additional table migration is required for this workflow.


## Attendance correction and HOD approval

Locked attendance is never edited directly by faculty. The correction workflow is mounted under `/api/v1/institutions/{institution_id}/attendance`:

- `POST /records/{attendance_record_id}/corrections` — Faculty (or an HOD acting as assigned teaching faculty) requests a new status and supplies a reason of at least 10 characters.
- `GET /corrections/pending` — HOD retrieves pending requests only for departments where their own faculty profile has an active HOD assignment.
- `POST /corrections/{correction_id}/review` — HOD approves or rejects a request, optionally adding a review note.

The service verifies that the requesting faculty member owns the original attendance session, that the session is locked, and that the requested status differs from the current status. A request cannot be reviewed by its requester. Approval changes the attendance record; rejection leaves it unchanged. Both outcomes retain the request and reviewer history. A partial unique index allows only one pending correction per attendance record, and audit events are written in the same transaction as requests and decisions.

Migration `0014_attendance_correction_workflow` adds the pending-request uniqueness and status/decision constraints. Apply `alembic upgrade head` before using these routes. The workflow has unit-level request/review schema tests; live PostgreSQL transaction, authorization and concurrency integration tests are still required. The Staff portal at `/portals` now includes a faculty correction-request form for locked sessions and an HOD department-scoped approval queue.


## Student Academic Intelligence

The authenticated student dashboard now returns explainable academic insights derived from the student's own active enrollment and published records:

- Overall and subject-wise attendance risk alerts use present + late as attended and exclude excused sessions from the denominator.
- The initial planning baseline is 75%. This is a transparent product default, **not a claim about an institution's official examination eligibility policy**. Institution-specific policy configuration is a future requirement.
- For below-threshold attendance, the API estimates the minimum consecutive attended classes required to reach the baseline, assuming no further absences.
- Published examination performance includes the average and latest percentage plus a directional trend based on the recent published records returned by the dashboard.
- Improvement recommendations are deterministic and explain which attendance or performance signal triggered them; they are not AI-generated predictions.

The response adds `attendance_threshold_percentage`, `attendance_alerts`, `performance_summary`, and `improvement_recommendations`. The student portal displays warning/critical attendance cards, performance summary, and next-best actions. Unit tests cover recovery arithmetic, empty records, risk levels, trends, and recommendation generation. The analytics are read-only and do not alter attendance, marks, or fee records.
