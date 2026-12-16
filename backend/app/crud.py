from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from app import models, schemas
from app.security import get_password_hash  # <-- Changed import
from uuid import uuid4  # <-- Changed import

# ---------- User (Admin) ----------
def get_user_by_email(db: Session, email: str):
    return db.query(models.AdminUser).filter(models.AdminUser.email == email).first()

def create_admin_user(
    db: Session,
    email: str,
    password: str,
    full_name: str = "",
    role: str = "admin",
    is_approved: bool = True,
):
    hashed = get_password_hash(password)
    db_user = models.AdminUser(
        email=email,
        hashed_password=hashed,
        full_name=full_name,
        role=role,
        is_approved=is_approved,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

# ---------- Employee ----------
def get_employee(db: Session, employee_id: int):
    return db.query(models.Employee).filter(models.Employee.id == employee_id, models.Employee.is_active == True).first()

def get_employees(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Employee).filter(models.Employee.is_active == True).offset(skip).limit(limit).all()

def create_employee(db: Session, employee: schemas.EmployeeCreate):
    db_employee = models.Employee(**employee.dict(), sync_id=str(uuid4()))
    db.add(db_employee)
    db.commit()
    db.refresh(db_employee)
    return db_employee

def update_employee(db: Session, employee_id: int, employee_update: schemas.EmployeeUpdate):
    db_employee = get_employee(db, employee_id)
    if not db_employee:
        return None
    if not db_employee.sync_id:
        db_employee.sync_id = str(uuid4())
    update_data = employee_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_employee, key, value)
    db.commit()
    db.refresh(db_employee)
    return db_employee

def soft_delete_employee(db: Session, employee_id: int):
    db_employee = get_employee(db, employee_id)
    if not db_employee:
        return None
    db_employee.is_active = False
    db.commit()
    return db_employee

# ---------- Evaluation ----------
def calculate_overall(dimensions: List[schemas.DimensionScoreCreate]):
    def value(dimension, key: str, default: float = 1.0):
        return dimension.get(key, default) if isinstance(dimension, dict) else getattr(dimension, key, default)

    total_weight = sum(value(d, "weight") for d in dimensions)
    weighted_sum = sum(value(d, "score") * value(d, "weight") for d in dimensions)
    overall_score = weighted_sum / total_weight if total_weight > 0 else 0
    overall_percentage = overall_score * 20
    return overall_score, overall_percentage

def create_evaluation(db: Session, eval_data: schemas.EvaluationCreate, created_by: str):
    # Validate employee exists and active
    employee = get_employee(db, eval_data.employee_id)
    if not employee:
        return None

    overall_score, overall_percentage = calculate_overall(eval_data.dimensions)

    supervisor_id = eval_data.supervisor_id
    if supervisor_id is None:
        creator = get_user_by_email(db, created_by)
        if creator and creator.role == "supervisor":
            supervisor_id = creator.id

    db_eval = models.Evaluation(
        employee_id=eval_data.employee_id,
        evaluation_date=eval_data.evaluation_date,
        overall_score=overall_score,
        overall_percentage=overall_percentage,
        overall_comment=eval_data.overall_comment,
        created_by=created_by,
        supervisor_id=supervisor_id,
        status=models.EvaluationStatus.DRAFT.value,
        sync_id=str(uuid4()),
    )
    db.add(db_eval)
    db.flush()  # to get the evaluation id

    for dim in eval_data.dimensions:
        db_dim = models.DimensionScore(
            evaluation_id=db_eval.id,
            dimension_name=dim.dimension_name,
            score=dim.score,
            comment=dim.comment,
            weight=dim.weight
        )
        db.add(db_dim)

    db.commit()
    db.refresh(db_eval)
    return db_eval

def get_evaluations_for_employee(db: Session, employee_id: int):
    return db.query(models.Evaluation).filter(models.Evaluation.employee_id == employee_id).all()

def get_evaluation(db: Session, evaluation_id: int):
    return db.query(models.Evaluation).filter(models.Evaluation.id == evaluation_id).first()

def save_evaluation_feedback(
    db: Session,
    evaluation: models.Evaluation,
    reviewer: models.AdminUser,
    relationship: str,
    ratings: List[schemas.DimensionScoreCreate],
    comment: Optional[str] = None,
):
    """
    Upsert a Feedback row for one reviewer on one evaluation.
    Called by the 360 stage endpoints (Self / Supervisor / HR).
    Does NOT commit — the caller is responsible for commit_and_backup(db).
    """
    rating_data = [
        r.model_dump() if hasattr(r, "model_dump") else r for r in ratings
    ]
    feedback = (
        db.query(models.Feedback)
        .filter(
            models.Feedback.evaluation_id == evaluation.id,
            models.Feedback.reviewer_id == reviewer.id,
        )
        .first()
    )
    if feedback is None:
        feedback = models.Feedback(
            evaluation_id=evaluation.id,
            reviewer_id=reviewer.id,
            reviewer_relationship=relationship,
        )
        db.add(feedback)
    feedback.reviewer_relationship = relationship
    feedback.ratings = rating_data
    feedback.comment = comment
    return feedback

# ---------- Dashboard ----------
def get_dashboard_summary(db: Session):
    total_employees = db.query(models.Employee).filter(models.Employee.is_active == True).count()
    evaluation_count = db.query(models.Evaluation).count()
    avg_score = db.query(func.avg(models.Evaluation.overall_score)).scalar() or 0.0

    # Department breakdown
    dept_stats = db.query(
        models.Employee.department,
        func.avg(models.Evaluation.overall_score).label("avg_score"),
        func.count(func.distinct(models.Employee.id)).label("emp_count")
    ).join(models.Evaluation, models.Employee.id == models.Evaluation.employee_id)\
     .filter(models.Employee.is_active == True)\
     .group_by(models.Employee.department).all()

    dept_breakdown = [
        schemas.DepartmentBreakdown(
            department=dept,
            average_score=avg,
            employee_count=count
        ) for dept, avg, count in dept_stats
    ]

    return schemas.DashboardSummary(
        total_employees=total_employees,
        average_score=avg_score,
        evaluation_count=evaluation_count,
        department_breakdown=dept_breakdown
    )