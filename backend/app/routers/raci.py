from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import get_current_user
from app import models
from app.raci import RACI_MATRIX, get_raci_for_stage


router = APIRouter(prefix="/api/raci", tags=["raci"])


@router.get("")
def get_raci(current_user: models.AdminUser = Depends(get_current_user)):
    return {stage: get_raci_for_stage(stage) for stage in RACI_MATRIX}


@router.get("/{stage}")
def get_stage_raci(
    stage: str,
    current_user: models.AdminUser = Depends(get_current_user),
):
    if stage not in RACI_MATRIX:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="RACI stage not found")
    return get_raci_for_stage(stage)
