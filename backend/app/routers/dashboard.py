from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app import schemas, crud
from app.auth import get_current_user
from app.models import AdminUser

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

@router.get("/summary", response_model=schemas.DashboardSummary)
def dashboard_summary(db: Session = Depends(get_db),
                      current_user: AdminUser = Depends(get_current_user)):
    return crud.get_dashboard_summary(db)