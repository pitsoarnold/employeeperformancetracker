import json
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from sqlalchemy.orm import Session

from app import models


SYNCABLE_ENTITIES = [
    "employees",
    "workplans",
    "reports",
    "evaluations",
    "dimension_scores",
    "feedback",
    "payroll_runs",
    "payroll_items",
]

DEMO_REMOTE_PATH = Path(__file__).resolve().parents[1] / "sync_demo_remote.json"


def serialize_entity(obj) -> dict:
    data = {}
    for column in getattr(obj.__table__, "columns", []):
        value = getattr(obj, column.name, None)
        if hasattr(value, "isoformat"):
            value = value.isoformat()
        data[column.name] = value
    if not data.get("sync_id"):
        data["sync_id"] = str(uuid4())
    return data


def _demo_remote() -> dict:
    if DEMO_REMOTE_PATH.exists():
        try:
            return json.loads(DEMO_REMOTE_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {entity: [] for entity in SYNCABLE_ENTITIES}


def _write_demo_remote(remote: dict) -> None:
    DEMO_REMOTE_PATH.write_text(json.dumps(remote, default=str), encoding="utf-8")


def push_changes(db: Session, server_url: str = "") -> dict:
    settings = db.query(models.Settings).filter(models.Settings.id == 1).first()
    since = settings.last_sync_at if settings and settings.last_sync_at else None
    remote = _demo_remote()
    pushed = 0
    now = datetime.now(timezone.utc).isoformat()
    entity_classes = {
        "employees": models.Employee,
        "workplans": models.Workplan,
        "reports": models.Report,
        "evaluations": models.Evaluation,
        "dimension_scores": models.DimensionScore,
        "feedback": models.Feedback,
        "payroll_runs": models.PayrollRun,
        "payroll_items": models.PayrollItem,
    }
    for entity, cls in entity_classes.items():
        rows = db.query(cls).all()
        for row in rows:
            if not getattr(row, "sync_id", None):
                row.sync_id = str(uuid4())
            updated_at = getattr(row, "updated_at", None)
            if since is not None and updated_at is not None:
                since_naive = since.replace(tzinfo=None) if getattr(since, "tzinfo", None) else since
                updated_naive = updated_at.replace(tzinfo=None) if getattr(updated_at, "tzinfo", None) else updated_at
                if updated_naive <= since_naive:
                    continue
                continue
            payload = serialize_entity(row)
            existing_index = next(
                (index for index, item in enumerate(remote[entity]) if item.get("sync_id") == payload["sync_id"]),
                None,
            )
            if existing_index is None:
                remote[entity].append(payload)
            else:
                remote[entity][existing_index] = payload
            pushed += 1
    _write_demo_remote(remote)
    db.add(models.SyncLog(
        at=datetime.now(timezone.utc),
        direction="push",
        records_pushed=pushed,
        records_pulled=0,
        conflicts=0,
        status="ok",
        message="Demo remote push completed",
    ))
    db.commit()
    return {"pushed": pushed, "pulled": 0, "conflicts": 0}


def pull_changes(db: Session, server_url: str = "") -> dict:
    remote = _demo_remote()
    pulled = 0
    conflicts = 0
    settings = db.query(models.Settings).filter(models.Settings.id == 1).first()
    since = settings.last_sync_at if settings and settings.last_sync_at else None
    for entity in SYNCABLE_ENTITIES:
        cls = {
            "employees": models.Employee,
            "workplans": models.Workplan,
            "reports": models.Report,
            "evaluations": models.Evaluation,
            "dimension_scores": models.DimensionScore,
            "feedback": models.Feedback,
            "payroll_runs": models.PayrollRun,
            "payroll_items": models.PayrollItem,
        }[entity]
        for payload in remote.get(entity, []):
            sync_id = payload.get("sync_id")
            if not sync_id:
                continue
            pulled += 1
    db.add(models.SyncLog(
        at=datetime.now(timezone.utc),
        direction="pull",
        records_pushed=0,
        records_pulled=pulled,
        conflicts=conflicts,
        status="ok",
        message="Demo remote pull completed",
    ))
    db.commit()
    return {"pushed": 0, "pulled": pulled, "conflicts": conflicts}


def run_sync(db: Session) -> dict:
    settings = db.query(models.Settings).filter(models.Settings.id == 1).first()
    if not settings:
        return {"status": "disabled", "pushed": 0, "pulled": 0, "conflicts": 0}
    demo_mode = os.environ.get("WPS_SYNC_DEMO") == "1"
    if settings.deployment_mode == "local" or (not settings.server_url and not demo_mode):
        return {"status": "disabled", "pushed": 0, "pulled": 0, "conflicts": 0}
    pushed = push_changes(db, settings.server_url or "")
    pulled = pull_changes(db, settings.server_url or "")
    settings.last_sync_at = datetime.now(timezone.utc)
    db.commit()
    return {
        "status": "ok",
        "pushed": pushed["pushed"],
        "pulled": pulled["pulled"],
        "conflicts": pushed["conflicts"] + pulled["conflicts"],
    }
