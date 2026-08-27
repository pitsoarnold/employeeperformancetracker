from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, Base, SessionLocal
from app.routers import auth, employees, evaluations, dashboard, reports
from app import models, crud

# Create tables
Base.metadata.create_all(bind=engine)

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
    finally:
        db.close()

seed_admin()

app = FastAPI(title="Employee Performance Tracker API")

# CORS configuration
origins = [
    "http://localhost:5173",
    "https://*.lovable.app",
    "*",  # allow all for testing
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(employees.router)
app.include_router(evaluations.router)
app.include_router(dashboard.router)
app.include_router(reports.router)

@app.get("/")
def root():
    return {"message": "Employee Performance Tracker API"}