from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db, commit_and_backup
from app import schemas, crud
from app.auth import get_current_user
from app.models import AdminUser

router = APIRouter(prefix="/api/employees", tags=["employees"])

@router.get("/", response_model=List[schemas.EmployeeOut])
def list_employees(skip: int = 0, limit: int = 100, db: Session = Depends(get_db),
                   current_user: AdminUser = Depends(get_current_user)):
    employees = crud.get_employees(db, skip=skip, limit=limit)
    return employees

@router.post("/", response_model=schemas.EmployeeOut, status_code=status.HTTP_201_CREATED)
def create_employee(employee: schemas.EmployeeCreate, db: Session = Depends(get_db),
                    current_user: AdminUser = Depends(get_current_user)):
    db_employee = crud.create_employee(db, employee)
    commit_and_backup(db)  # backup after write
    return db_employee

@router.get("/{employee_id}", response_model=schemas.EmployeeOut)
def get_employee(employee_id: int, db: Session = Depends(get_db),
                 current_user: AdminUser = Depends(get_current_user)):
    db_employee = crud.get_employee(db, employee_id)
    if not db_employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    return db_employee

@router.put("/{employee_id}", response_model=schemas.EmployeeOut)
def update_employee(employee_id: int, employee_update: schemas.EmployeeUpdate,
                    db: Session = Depends(get_db),
                    current_user: AdminUser = Depends(get_current_user)):
    db_employee = crud.update_employee(db, employee_id, employee_update)
    if not db_employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    commit_and_backup(db)
    return db_employee

@router.delete("/{employee_id}", response_model=schemas.EmployeeOut)
def delete_employee(employee_id: int, db: Session = Depends(get_db),
                    current_user: AdminUser = Depends(get_current_user)):
    db_employee = crud.soft_delete_employee(db, employee_id)
    if not db_employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    commit_and_backup(db)
    return db_employee