# WPS Employee Performance Tracker

The WPS Workplace Solutions Employee Performance Tracker is an offline-capable workplan and report intelligence system. It combines employee workplans, self-reported progress, supervisor evaluations, and account administration in a branded dashboard.

## Features

- Role-aware Admin, Supervisor, and Employee accounts; employee registrations await admin approval.
- Workplans with validated report submissions and device-local report drafts.
- Supervisor evaluations and a Performance Index. Once both inputs are available, the index is the average of the report's completed-task percentage and the latest supervisor evaluation percentage.
- Supervisor/HR dashboard comparing self-reported progress with supervisor scores.
- Local rule-based WPS coaching assistant that works without an AI service or network connection.
- SQLite persistence, repeatable sample-data seeding, and a Windows Electron desktop installer.

## Run the web app locally

1. Install the dependencies:

   ```powershell
   npm ci
   cd backend
   .\venv312\Scripts\python.exe -m pip install -r requirements.txt
   ```

   Create `backend\venv312` with Python 3.12 if it does not already exist.

2. Configure the repository-root `.env` for the deployment you want. Common settings include:

   ```dotenv
   VITE_API_BASE_URL=http://127.0.0.1:8000/api
   VITE_USE_MOCK=false
   WPS_SECRET_KEY=<a-long-random-secret>
   WPS_CORS_ORIGINS=http://localhost:5173
   ```

   The backend loads `.env` from the repository root. Without `DATABASE_URL`, it stores SQLite data in a user-writable WPS data directory. `DATABASE_URL` can override this for hosted deployments. Set a stable `WPS_SECRET_KEY` in cloud hosting.

3. Start the API and frontend in separate terminals:

   ```powershell
   cd backend
   .\venv312\Scripts\python.exe run_backend.py
   ```

   ```powershell
   npm run dev
   ```

   The API listens on `127.0.0.1:8000`; Vite uses its configured development port.

On a new local database the bootstrap administrator is `admin@wps.com` with password `password`. Change that password immediately. For production, configure a secure administrator credential before exposing the service.

## Accounts and performance data

- Employees can register from the Register page. Their accounts remain pending until an administrator approves them.
- Administrators can create Admin, Supervisor, and Employee accounts, approve registrations, and reset user passwords.
- The forgot-password flow records a request without confirming whether an email address exists. An administrator completes the reset.
- Employees create workplans and submit reports against the plan's task list. Only planned tasks can be reported as completed.
- The Performance Index is not shown until both a report and supervisor evaluation exist. It is calculated as:

  `Performance Index = (self-reported completion % + supervisor evaluation %) / 2`

  For example, 80% self-reported completion and a 65% supervisor score produce 72.5%.
- The WPS AI Assistant is a local rule-based coach. It does not send employee data to an external AI service.

## Seed sample data

From `backend`, run:

```powershell
.\venv312\Scripts\python.exe seed.py
```

The script idempotently adds five realistic employee profiles, workplans, reports, and supervisor evaluations to the database selected by the backend configuration. It does not create login accounts for those sample employees.

## Build the Windows desktop installer

The project already uses Electron, so the desktop app stays on Electron rather than adding a second wrapper. The installer build requires Node.js/npm and the Python 3.12 backend environment at `backend\venv312`.

Run from the repository root:

```powershell
.\build_final.ps1
```

The script installs locked frontend and backend dependencies, creates `backend\dist\wps-backend.exe`, builds the frontend with the local API URL from `.env.desktop`, and packages the NSIS installer. The installer is written to `release\`.

The desktop application serves its bundled frontend at `http://127.0.0.1:4173` and starts its bundled API at `http://127.0.0.1:8000`. Both ports must be available. The stable frontend origin keeps localStorage report drafts available across restarts. SQLite data, the generated JWT secret, and backend logs are stored in Electron's user-data directory; the app does not use the hosted API or require internet access for its core workflows.

## Verification

Run backend tests:

```powershell
cd backend
.\venv312\Scripts\python.exe -m pytest
```

Build the web frontend:

```powershell
npm run build
```
