from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.auth import get_current_user
from app.database import get_db


router = APIRouter(prefix="/api/settings", tags=["settings"])


def get_settings_row(db: Session) -> models.Settings:
    settings = db.query(models.Settings).filter(models.Settings.id == 1).first()
    if settings is None:
        settings = models.Settings(id=1, firm_name="WPS", deployment_mode="local", server_url=None)
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


@router.get("", response_model=schemas.SettingsOut)
def get_settings(
    db: Session = Depends(get_db),
    current_user: models.AdminUser = Depends(get_current_user),
):
    if current_user.role not in {"admin", "hr"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Settings are restricted")
    settings = get_settings_row(db)
    return schemas.SettingsOut(
        firm_name=settings.firm_name,
        deployment_mode=settings.deployment_mode,
        server_url=settings.server_url,
    )


@router.put("", response_model=schemas.SettingsOut)
def update_settings(
    update: schemas.SettingsUpdate,
    db: Session = Depends(get_db),
    current_user: models.AdminUser = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only administrators can update settings")
    if update.server_url and not update.server_url.startswith(("http://", "https://")):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Server URL must use http or https")
    settings = get_settings_row(db)
    settings.firm_name = update.firm_name
    settings.deployment_mode = update.deployment_mode
    settings.server_url = update.server_url
    db.commit()
    db.refresh(settings)
    return settings
