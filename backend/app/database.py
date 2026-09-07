import os
import shutil
from datetime import datetime
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Determine a user-writable data directory.
# On Windows: %APPDATA%\WPSPerformanceTracker
# On macOS/Linux: ~/.wps_performance_tracker
if os.name == 'nt':  # Windows
    DATA_DIR = Path(os.environ.get('APPDATA', Path.home())) / 'WPSPerformanceTracker'
else:
    DATA_DIR = Path.home() / '.wps_performance_tracker'

# Ensure the data directory exists
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Database file inside the data directory
DB_PATH = DATA_DIR / 'wps.db'
DATABASE_URL = f"sqlite:///{DB_PATH}"

# Backup directory inside the data directory
BACKUP_DIR = DATA_DIR / 'backups'
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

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
    """Copy the SQLite file to the backups folder with a timestamp."""
    if DB_PATH.exists():
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"wps_backup_{timestamp}.db"
        backup_path = BACKUP_DIR / backup_filename
        shutil.copy2(DB_PATH, backup_path)
        return backup_path
    return None

def commit_and_backup(db):
    """Commit the current transaction and create a database backup."""
    db.commit()
    backup_database()