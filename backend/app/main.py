import sys as _sys
from pathlib import Path as _Path
_backend_root = str(_Path(__file__).resolve().parents[1])
if _backend_root not in _sys.path:
    _sys.path.insert(0, _backend_root)

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text
from app.database import engine, Base, SessionLocal
from app.routers import auth, employees, evaluations, dashboard, reports, workplans, performance, raci, settings, payroll, sync, assistant
from app import models, crud

# Create tables
Base.metadata.create_all(bind=engine)
user_columns = {column["name"] for column in inspect(engine).get_columns("admin_users")}
with engine.begin() as connection:
    if "full_name" not in user_columns:
        connection.execute(text("ALTER TABLE admin_users ADD COLUMN full_name VARCHAR NOT NULL DEFAULT ''"))
    if "role" not in user_columns:
        connection.execute(text("ALTER TABLE admin_users ADD COLUMN role VARCHAR NOT NULL DEFAULT 'admin'"))
    if "is_approved" not in user_columns:
        connection.execute(text("ALTER TABLE admin_users ADD COLUMN is_approved BOOLEAN NOT NULL DEFAULT 1"))
    if "is_active" not in user_columns:
        connection.execute(text("ALTER TABLE admin_users ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT 1"))
    if "department" not in user_columns:
        connection.execute(text("ALTER TABLE admin_users ADD COLUMN department VARCHAR"))
    if "job_title" not in user_columns:
        connection.execute(text("ALTER TABLE admin_users ADD COLUMN job_title VARCHAR"))
    if "password_reset_requested" not in user_columns:
        connection.execute(text("ALTER TABLE admin_users ADD COLUMN password_reset_requested BOOLEAN NOT NULL DEFAULT 0"))
    evaluation_columns = {column["name"] for column in inspect(engine).get_columns("evaluations")}
    if "status" not in evaluation_columns:
        connection.execute(text("ALTER TABLE evaluations ADD COLUMN status VARCHAR NOT NULL DEFAULT 'Completed'"))
    if "supervisor_id" not in evaluation_columns:
        connection.execute(text("ALTER TABLE evaluations ADD COLUMN supervisor_id INTEGER REFERENCES admin_users(id)"))
    if "employee_self_rating" not in evaluation_columns:
        connection.execute(text("ALTER TABLE evaluations ADD COLUMN employee_self_rating JSON"))
    if "supervisor_rating" not in evaluation_columns:
        connection.execute(text("ALTER TABLE evaluations ADD COLUMN supervisor_rating JSON"))
    if "hr_final_rating" not in evaluation_columns:
        connection.execute(text("ALTER TABLE evaluations ADD COLUMN hr_final_rating JSON"))
    employee_columns = {column["name"] for column in inspect(engine).get_columns("employees")}
    if "branch" not in employee_columns:
        connection.execute(text("ALTER TABLE employees ADD COLUMN branch TEXT"))
    if "supervisor_id" not in employee_columns:
        connection.execute(text("ALTER TABLE employees ADD COLUMN supervisor_id INTEGER"))
    if "base_salary" not in employee_columns:
        connection.execute(text("ALTER TABLE employees ADD COLUMN base_salary REAL NOT NULL DEFAULT 0"))
    if "bank_account" not in employee_columns:
        connection.execute(text("ALTER TABLE employees ADD COLUMN bank_account TEXT"))
    if "tax_number" not in employee_columns:
        connection.execute(text("ALTER TABLE employees ADD COLUMN tax_number TEXT"))
    if "pension_rate" not in employee_columns:
        connection.execute(text("ALTER TABLE employees ADD COLUMN pension_rate REAL NOT NULL DEFAULT 0"))
    if "sync_id" not in employee_columns:
        connection.execute(text("ALTER TABLE employees ADD COLUMN sync_id TEXT"))
    if "is_deleted" not in employee_columns:
        connection.execute(text("ALTER TABLE employees ADD COLUMN is_deleted BOOLEAN NOT NULL DEFAULT 0"))
    for table_name in [
        "workplans", "reports", "evaluations", "dimension_scores",
        "feedback", "payroll_runs", "payroll_items",
    ]:
        columns = {column["name"] for column in inspect(engine).get_columns(table_name)}
        if "sync_id" not in columns:
            connection.execute(text(f"ALTER TABLE {table_name} ADD COLUMN sync_id TEXT"))
        if "is_deleted" not in columns:
            connection.execute(text(f"ALTER TABLE {table_name} ADD COLUMN is_deleted BOOLEAN NOT NULL DEFAULT 0"))
        if "updated_at" not in columns:
            connection.execute(text(f"ALTER TABLE {table_name} ADD COLUMN updated_at DATETIME"))
    connection.execute(text(
        "CREATE TABLE IF NOT EXISTS settings "
        "(id INTEGER PRIMARY KEY, firm_name VARCHAR NOT NULL DEFAULT 'WPS', "
        "deployment_mode VARCHAR NOT NULL DEFAULT 'local', server_url VARCHAR, last_sync_at DATETIME)"
    ))
    settings_columns = {column["name"] for column in inspect(engine).get_columns("settings")}
    if "last_sync_at" not in settings_columns:
        connection.execute(text("ALTER TABLE settings ADD COLUMN last_sync_at DATETIME"))
    with SessionLocal() as db:
        if db.query(models.Settings).filter(models.Settings.id == 1).first() is None:
            db.add(models.Settings(id=1, firm_name="WPS", deployment_mode="local", server_url=None))
            db.commit()

# Seed admin user if not exists
def seed_admin():
    db = SessionLocal()
    try:
        existing = db.query(models.AdminUser).filter(models.AdminUser.email == "admin@wps.com").first()
        if not existing:
            crud.create_admin_user(db, email="admin@wps.com", password="password")
            print("Admin user created.")
        else:
            print("Admin user already exists. Skipping seed.")
    except Exception as e:
        db.rollback()
        print(f"Seed skipped or failed: {e}")
        raise
    finally:
        db.close()

seed_admin()

# ---- Seed client demo data if DB is empty (Render free tier is ephemeral) ----
try:
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
    from seed import seed_demo_data as _seed_demo_data

    with SessionLocal() as _seed_db:
        if _seed_db.query(models.Employee).count() == 0:
            _counts = _seed_demo_data(_seed_db)
            print("Client demo data seeded:", _counts)
        else:
            print("Client demo data already present - skipping seed.")
except Exception as _e:
    print(f"Client demo seed skipped: {_e}")

app = FastAPI(title="Employee Performance Tracker API")

# CORS configuration
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:4181",
    "http://localhost:8080",
    "https://wps-employeeperformancetracker.netlify.app",
]
origins.extend(
    origin.strip()
    for origin in os.environ.get("WPS_CORS_ORIGINS", "").split(",")
    if origin.strip()
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"^(?:https://[a-zA-Z0-9-]+\.(?:netlify|lovable)\.app|http://(?:127\.0\.0\.1|localhost):\d+)$",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(employees.router)
app.include_router(evaluations.router)
app.include_router(dashboard.router)
app.include_router(reports.router)
app.include_router(workplans.router)
app.include_router(performance.router)
app.include_router(raci.router)
app.include_router(settings.router)
app.include_router(payroll.router)
app.include_router(sync.router)
app.include_router(assistant.router)

@app.get("/")
def root():
    return {"message": "Employee Performance Tracker API"}
