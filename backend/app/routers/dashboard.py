from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app import schemas, crud
from app.auth import get_current_user
from app.models import AdminUser, Employee, Evaluation
from sqlalchemy import func

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

@router.get("/summary", response_model=schemas.DashboardSummary)
def dashboard_summary(db: Session = Depends(get_db),
                      current_user: AdminUser = Depends(get_current_user)):
    if current_user.role in {"admin", "hr"}:
        return crud.get_dashboard_summary(db)
    if current_user.role == "employee":
        employee = db.query(Employee).filter(
            Employee.email == current_user.email,
            Employee.is_active.is_(True),
        ).first()
        if employee is None:
            return schemas.DashboardSummary(
                total_employees=0,
                average_score=0,
                evaluation_count=0,
                department_breakdown=[],
            )
        evaluations = db.query(Evaluation).filter(Evaluation.employee_id == employee.id).all()
        average = max(evaluations, key=lambda item: item.evaluation_date).overall_score if evaluations else 0.0
        return schemas.DashboardSummary(
            total_employees=1,
            average_score=average,
            evaluation_count=len(evaluations),
            department_breakdown=[],
        )
    if current_user.role == "supervisor":
        employees = db.query(Employee).filter(
            Employee.supervisor_id == current_user.id,
            Employee.is_active.is_(True),
        ).all()
        employee_ids = [employee.id for employee in employees]
        evaluations = db.query(Evaluation).filter(Evaluation.employee_id.in_(employee_ids)).all() if employee_ids else []
        average = (
            sum(evaluation.overall_score for evaluation in evaluations) / len(evaluations)
            if evaluations else 0.0
        )
        return schemas.DashboardSummary(
            total_employees=len(employees),
            average_score=average,
            evaluation_count=len(evaluations),
            department_breakdown=[],
        )
    from fastapi import HTTPException, status

    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Dashboard access denied")