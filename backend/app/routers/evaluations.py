from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db, commit_and_backup
from app import schemas, crud
from app.auth import get_current_user
from app.models import AdminUser

router = APIRouter(prefix="/api", tags=["evaluations"])

@router.post("/evaluations", response_model=schemas.EvaluationOut, status_code=status.HTTP_201_CREATED)
def create_evaluation(eval_data: schemas.EvaluationCreate, db: Session = Depends(get_db),
                      current_user: AdminUser = Depends(get_current_user)):
    if current_user.role not in {"admin", "supervisor"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only administrators and supervisors can provide HR scores")
    db_eval = crud.create_evaluation(db, eval_data, created_by=current_user.email)
    if not db_eval:
        raise HTTPException(status_code=404, detail="Employee not found")
    commit_and_backup(db)
    return db_eval

@router.get("/employees/{employee_id}/evaluations", response_model=List[schemas.EvaluationOut])
def list_employee_evaluations(employee_id: int, db: Session = Depends(get_db),
                              current_user: AdminUser = Depends(get_current_user)):
    evaluations = crud.get_evaluations_for_employee(db, employee_id)
    return evaluations

@router.get("/evaluations/{evaluation_id}", response_model=schemas.EvaluationOut)
def get_evaluation(evaluation_id: int, db: Session = Depends(get_db),
                   current_user: AdminUser = Depends(get_current_user)):
    db_eval = crud.get_evaluation(db, evaluation_id)
    if not db_eval:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    return db_eval