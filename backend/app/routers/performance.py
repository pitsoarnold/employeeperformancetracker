from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app import models, schemas
from app.auth import get_current_user
from app.database import get_db

router = APIRouter(prefix="/api/performance", tags=["performance intelligence"])


@router.get("/overview", response_model=list[schemas.PerformanceOverview])
def performance_overview(
    db: Session = Depends(get_db),
    current_user: models.AdminUser = Depends(get_current_user),
):
    query = db.query(models.Employee).options(
        joinedload(models.Employee.workplans).joinedload(models.Workplan.report),
        joinedload(models.Employee.evaluations),
    ).filter(models.Employee.is_active.is_(True))
    if current_user.role == "employee":
        query = query.filter(models.Employee.email == current_user.email)
    elif current_user.role == "supervisor":
        query = query.filter(models.Evaluation.supervisor_id == current_user.id)
    elif current_user.role not in {"admin", "hr"}:
        from fastapi import HTTPException, status

        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot view performance data")
    employees = query.order_by(models.Employee.name).all()

    overview = []
    for employee in employees:
        workplan = max(employee.workplans, key=lambda item: item.created_at, default=None)
        report = workplan.report if workplan else None
        evaluation = max(employee.evaluations, key=lambda item: item.evaluation_date, default=None)
        self_reported = (
            round(len(report.completed_tasks) / len(workplan.tasks) * 100, 1)
            if report and workplan and workplan.tasks
            else None
        )
        supervisor_score = evaluation.overall_percentage if evaluation else None
        performance_index = (
            round((self_reported + supervisor_score) / 2, 1)
            if self_reported is not None and supervisor_score is not None
            else None
        )
        overview.append(
            schemas.PerformanceOverview(
                employee_id=employee.id,
                employee_name=employee.name,
                department=employee.department,
                workplan_id=workplan.id if workplan else None,
                workplan_title=workplan.title if workplan else None,
                self_reported_percentage=self_reported,
                supervisor_score=supervisor_score,
                performance_index=performance_index,
            )
        )
    return overview
