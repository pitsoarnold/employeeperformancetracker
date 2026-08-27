@echo off
start "Backend" cmd /k "cd backend && venv312\Scripts\activate && uvicorn app.main:app --reload --port 8000"
start "Frontend" cmd /k "npm run dev"
start "" http://localhost:8080