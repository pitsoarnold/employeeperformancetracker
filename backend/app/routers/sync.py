from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import models
from app.auth import get_current_user
from app.database import get_db
from app.sync import push_changes, pull_changes, run_sync


router = APIRouter(prefix="/api/sync", tags=["sync"])


def require_sync_admin(current_user: models.AdminUser) -> None:
    if current_user.role not in {"admin", "hr"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sync access is restricted")


@router.post("/push")
def sync_push(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: models.AdminUser = Depends(get_current_user),
):
    require_sync_admin(current_user)
    return push_changes(db, "")


@router.get("/pull")
def sync_pull(
    since: str | None = None,
    db: Session = Depends(get_db),
    current_user: models.AdminUser = Depends(get_current_user),
):
    require_sync_admin(current_user)
    return pull_changes(db, "")


@router.post("/now")
def sync_now(db: Session = Depends(get_db), current_user: models.AdminUser = Depends(get_current_user)):
    require_sync_admin(current_user)
    return run_sync(db)


@router.get("/status")
def sync_status(db: Session = Depends(get_db), current_user: models.AdminUser = Depends(get_current_user)):
    require_sync_admin(current_user)
    settings = db.query(models.Settings).filter(models.Settings.id == 1).first()
    pending = 0
    for cls in [
        models.Employee,
        models.Workplan,
        models.Report,
        models.Evaluation,
        models.DimensionScore,
        models.Feedback,
        models.PayrollRun,
        models.PayrollItem,
    ]:
        pending += db.query(cls).count()
    return {
        "deployment_mode": settings.deployment_mode if settings else "local",
        "server_url": settings.server_url if settings else None,
        "last_sync_at": settings.last_sync_at if settings else None,
        "pending_count": pending,
        "connection": "demo" if (settings and settings.deployment_mode == "cloud") else "local",
    }


@router.get("/logs")
def sync_logs(db: Session = Depends(get_db), current_user: models.AdminUser = Depends(get_current_user)):
    require_sync_admin(current_user)
    return db.query(models.SyncLog).order_by(models.SyncLog.at.desc()).limit(100).all()
