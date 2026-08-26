import os
import shutil
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = "sqlite:///./wps.db"
BACKUP_DIR = "backups"

# Ensure backup directory exists
os.makedirs(BACKUP_DIR, exist_ok=True)

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}  # needed for SQLite
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def backup_database():
    """Copy the SQLite file to backups folder with timestamp."""
    if os.path.exists("wps.db"):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"wps_backup_{timestamp}.db"
        backup_path = os.path.join(BACKUP_DIR, backup_filename)
        shutil.copy2("wps.db", backup_path)
        return backup_path
    return None

def commit_and_backup(db):
    """Commit the current transaction and create a database backup."""
    db.commit()
    backup_database()