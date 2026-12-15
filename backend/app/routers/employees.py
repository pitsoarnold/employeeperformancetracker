from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db, commit_and_backup
from app import schemas, crud
from app.auth import get_current_user
from app.models import AdminUser

router = APIRouter(prefix="/api/employees", tags=["employees"])

@router.get("", response_model=List[schemas.EmployeeOut])
def list_employees(branch: str | None = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db),
                   current_user: AdminUser = Depends(get_current_user)):
    from app import models

    query = db.query(models.Employee).filter(models.Employee.is_active.is_(True))
    if branch:
        query = query.filter(models.Employee.branch == branch)
    if current_user.role in {"admin", "hr"}:
        pass
    elif current_user.role == "supervisor":
        query = query.filter(models.Employee.supervisor_id == current_user.id)
    elif current_user.role == "employee":
        query = query.filter(models.Employee.email == current_user.email)
    else:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot view employees")
    employees = query.offset(skip).limit(limit).all()
    return employees

@router.post("", response_model=schemas.EmployeeOut, status_code=status.HTTP_201_CREATED)
def create_employee(employee: schemas.EmployeeCreate, db: Session = Depends(get_db),
                    current_user: AdminUser = Depends(get_current_user)):
    if current_user.role not in {"admin", "hr"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only administrators and HR can manage employees")
    db_employee = crud.create_employee(db, employee)
    commit_and_backup(db)  # backup after write
    return db_employee

@router.get("/{employee_id}", response_model=schemas.EmployeeOut)
def get_employee(employee_id: int, db: Session = Depends(get_db),
                 current_user: AdminUser = Depends(get_current_user)):
    db_employee = crud.get_employee(db, employee_id)
    if not db_employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    if current_user.role == "employee" and db_employee.email != current_user.email:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot view another employee")
    if current_user.role == "supervisor" and db_employee.supervisor_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot view employees outside your team")
    return db_employee

@router.put("/{employee_id}", response_model=schemas.EmployeeOut)
def update_employee(employee_id: int, employee_update: schemas.EmployeeUpdate,
                    db: Session = Depends(get_db),
                    current_user: AdminUser = Depends(get_current_user)):
    if current_user.role not in {"admin", "hr"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only administrators and HR can manage employees")
    db_employee = crud.update_employee(db, employee_id, employee_update)
    if not db_employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    commit_and_backup(db)
    return db_employee

@router.delete("/{employee_id}", response_model=schemas.EmployeeOut)
def delete_employee(employee_id: int, db: Session = Depends(get_db),
                    current_user: AdminUser = Depends(get_current_user)):
    if current_user.role not in {"admin", "hr"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only administrators and HR can manage employees")
    db_employee = crud.soft_delete_employee(db, employee_id)
    if not db_employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    commit_and_backup(db)
    return db_employee