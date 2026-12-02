import os
import shutil
import secrets
from datetime import datetime
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

# Determine a user-writable data directory.
# On Windows: %APPDATA%\WPSPerformanceTracker
# On macOS/Linux: ~/.wps_performance_tracker
configured_data_dir = os.environ.get("WPS_DATA_DIR")
if os.name == 'nt':  # Windows
    DATA_DIR = Path(configured_data_dir) if configured_data_dir else Path(os.environ.get('APPDATA', Path.home())) / 'WPSPerformanceTracker'
else:
    DATA_DIR = Path(configured_data_dir) if configured_data_dir else Path.home() / '.wps_performance_tracker'

# Ensure the data directory exists
DATA_DIR.mkdir(parents=True, exist_ok=True)

# A configured database URL takes precedence; desktop installs default to local SQLite.
DB_PATH = DATA_DIR / 'wps.db'
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{DB_PATH}")

# Backup directory inside the data directory
BACKUP_DIR = DATA_DIR / 'backups'
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

engine_options = {"pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    engine_options["connect_args"] = {"check_same_thread": False}
engine = create_engine(DATABASE_URL, **engine_options)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_or_create_secret_key() -> str:
    configured_key = os.environ.get("WPS_SECRET_KEY")
    if configured_key:
        return configured_key

    key_path = DATA_DIR / "auth.secret"
    if key_path.exists():
        return key_path.read_text(encoding="utf-8").strip()

    generated_key = secrets.token_urlsafe(48)
    key_path.write_text(generated_key, encoding="utf-8")
    try:
        key_path.chmod(0o600)
    except OSError:
        pass
    return generated_key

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