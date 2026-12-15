from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app import models, schemas
from app.auth import get_current_user
from app.database import get_db

router = APIRouter(prefix="/api", tags=["workplans and reports"])


def report_payload(report: models.Report, task_count: int) -> dict:
    completed_tasks = report.completed_tasks or []
    percentage = round(len(completed_tasks) / task_count * 100, 1) if task_count else 0.0
    return {
        "id": report.id,
        "workplan_id": report.workplan_id,
        "summary": report.summary,
        "completed_tasks": completed_tasks,
        "self_reported_percentage": percentage,
        "submitted_at": report.submitted_at,
    }


def workplan_payload(workplan: models.Workplan) -> dict:
    normalized_tasks = []
    for task in workplan.tasks or []:
        if isinstance(task, str):
            normalized_tasks.append({
                "title": task,
                "owner_role": "employee",
                "start_date": None,
                "due_date": None,
                "status": "Not Started",
                "kpi": None,
                "action": None,
                "challenge": None,
                "resolution": None,
            })
        elif isinstance(task, dict):
            normalized_tasks.append(task)
    report_task_count = len(normalized_tasks)
    return {
        "id": workplan.id,
        "employee_id": workplan.employee_id,
        "employee_name": workplan.employee.name,
        "title": workplan.title,
        "period": workplan.period,
        "tasks": normalized_tasks,
        "created_at": workplan.created_at,
        "report": report_payload(workplan.report, report_task_count) if workplan.report else None,
    }


def verify_employee_scope(employee: models.Employee, current_user: models.AdminUser) -> None:
    if current_user.role == "employee" and current_user.email != employee.email:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Employees can only access their own workplans")
    if current_user.role == "supervisor" and employee.supervisor_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Supervisors can only access their team workplans")


@router.get("/workplans", response_model=list[schemas.WorkplanOut])
def list_workplans(
    employee_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: models.AdminUser = Depends(get_current_user),
):
    query = db.query(models.Workplan).options(
        joinedload(models.Workplan.employee),
        joinedload(models.Workplan.report),
    )
    if current_user.role == "employee":
        employee = db.query(models.Employee).filter(models.Employee.email == current_user.email).first()
        if not employee:
            return []
        query = query.filter(models.Workplan.employee_id == employee.id)
    elif current_user.role == "supervisor":
        query = query.join(models.Employee).filter(models.Employee.supervisor_id == current_user.id)
    elif current_user.role not in {"admin", "hr"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot view workplans")
    elif employee_id is not None:
        query = query.filter(models.Workplan.employee_id == employee_id)

    return [workplan_payload(item) for item in query.order_by(models.Workplan.created_at.desc()).all()]


@router.post("/workplans", response_model=schemas.WorkplanOut, status_code=status.HTTP_201_CREATED)
def create_workplan(
    form_data: schemas.WorkplanCreate,
    db: Session = Depends(get_db),
    current_user: models.AdminUser = Depends(get_current_user),
):
    if current_user.role not in {"admin", "hr", "supervisor"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Employees cannot create workplans")
    employee = db.query(models.Employee).filter(
        models.Employee.id == form_data.employee_id,
        models.Employee.is_active.is_(True),
    ).first()
    if not employee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    verify_employee_scope(employee, current_user)

    normalized = []
    for task in form_data.tasks:
        if isinstance(task, str):
            title = task.strip()
            if title:
                normalized.append({
                    "title": title,
                    "owner_role": "employee",
                    "status": "Not Started",
                })
        else:
            title = task.title.strip()
            if title:
                normalized.append(task.model_dump())
    tasks = [task["title"] for task in normalized]
    if not tasks:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="A workplan must include at least one task")
    if len(set(tasks)) != len(tasks):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Workplan tasks must be unique")

    workplan = models.Workplan(
        employee_id=employee.id,
        title=form_data.title.strip(),
        period=form_data.period.strip(),
        tasks=normalized,
    )
    db.add(workplan)
    db.commit()
    db.refresh(workplan)
    return workplan_payload(workplan)


@router.post("/reports", response_model=schemas.ReportOut, status_code=status.HTTP_201_CREATED)
def submit_report(
    form_data: schemas.ReportCreate,
    db: Session = Depends(get_db),
    current_user: models.AdminUser = Depends(get_current_user),
):
    workplan = db.query(models.Workplan).options(
        joinedload(models.Workplan.employee),
        joinedload(models.Workplan.report),
    ).filter(models.Workplan.id == form_data.workplan_id).first()
    if not workplan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workplan not found")
    verify_employee_scope(workplan.employee, current_user)
    planned_tasks = set(
        task if isinstance(task, str) else task.get("title")
        for task in workplan.tasks
    )
    completed_tasks = [task.strip() for task in form_data.completed_tasks]
    if len(completed_tasks) != len(set(completed_tasks)) or not set(completed_tasks).issubset(planned_tasks):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Completed tasks must be unique tasks from the workplan")
    if workplan.report:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A report has already been submitted for this workplan")

    report = models.Report(
        workplan_id=workplan.id,
        summary=form_data.summary.strip(),
        completed_tasks=completed_tasks,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report_payload(report, len(planned_tasks))
