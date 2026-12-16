# WPS Employee Performance Tracker — repo context

Stack: FastAPI (backend/app/), TanStack Start + React 19 (src/), Electron (electron/main.cjs), PyInstaller + NSIS via `npm run electron:dist`.

Do NOT reference LITIGA terms: no `frontend/app.js`, no `.\build`, no `fastapi-backend.exe`, no `litiga`, no Onyx & Gold, no Tauri, no Rust, no matters.db.

Commands:
- Backend: `.\\backend\\venv312\\Scripts\\python.exe -m uvicorn app.main:app --port 8000 --reload --app-dir backend`
- Tests: `.\\backend\\venv312\\Scripts\\python.exe -m pytest .\\backend\\tests`
- Type check: `npx tsc --noEmit`
- Seed: `cd backend; .\\venv312\\Scripts\\python.exe seed.py`
- Frontend dev: `npm run dev` (opens http://localhost:8080)

Seeded accounts (password `password`):
- admin@wps.com (admin), hr@wps.com (hr), supervisor@wps.com (supervisor)
- mathabiso.rapholo@wps.com, manako.monare@wps.com, ... (11 employees)

ICON: `build/icon.ico` (WPS 256×256 ICO)