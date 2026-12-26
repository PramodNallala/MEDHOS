# MEDHOS Frontend

The MEDHOS student portal is built with Next.js 15, React 19 and TypeScript.

## Requirements

- Node.js 20.9+
- MEDHOS FastAPI backend running at `http://localhost:8000`
- A configured PostgreSQL database with MEDHOS migrations applied
- A student account with an active enrollment and an institution UUID

## Configure

From this directory:

```bash
npm install
```

Copy `.env.example` to `.env.local` and set the backend URL:

```env
NEXT_PUBLIC_MEDHOS_API_URL=http://localhost:8000
```

The browser calls the backend directly. The backend CORS allow-list must include the frontend origin (development default: `http://localhost:3000`).

## Run

```bash
npm run dev
```

Open `http://localhost:3000`.

## Student sign-in

Enter the account email and password, plus the institution UUID associated with the student's active enrollment. The frontend calls:

- `POST /api/v1/auth/login`
- `GET /api/v1/students/me/dashboard?institution_id=<uuid>`

The bearer token is kept in the active React page session only; it is not written to localStorage or sessionStorage. Signing out clears the dashboard view. The dashboard is populated from the authenticated student's API response; it does not ship sample student marks, attendance or fee amounts.

SkillMatrix and JARVIS navigation are shown as upcoming integration areas and are not presented as working features yet.

## Production notes

Use HTTPS, a production API origin, a managed authentication/session design, and an institution-aware onboarding flow before deployment. The current sign-in form asks the user to provide the institution UUID; a polished institution selection/onboarding experience is future work.
