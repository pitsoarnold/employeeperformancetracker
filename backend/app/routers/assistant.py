from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app import models
from app.assistant import answer, role_suggestions
from app.auth import get_current_user
from app.database import get_db


class AssistantChatRequest(BaseModel):
    message: str
    history: list[dict] | None = None


router = APIRouter(prefix="/api/assistant", tags=["assistant"])


@router.post("/chat")
def chat(
    request: AssistantChatRequest,
    db: Session = Depends(get_db),
    current_user: models.AdminUser = Depends(get_current_user),
):
    return answer(db, current_user, request.message, request.history)


@router.get("/suggestions")
def suggestions(
    db: Session = Depends(get_db),
    current_user: models.AdminUser = Depends(get_current_user),
):
    return role_suggestions(current_user, db)
