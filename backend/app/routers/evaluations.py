from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from typing import List
from app.database import get_db, commit_and_backup
from app import schemas, crud
from app.auth import get_current_user
from app.models import AdminUser, Employee, Evaluation, EvaluationStatus, Feedback
from app import raci
from app.incentives import calculate_bonus

router = APIRouter(prefix="/api", tags=["evaluations"])


def _evaluation_or_404(db: Session, evaluation_id: int) -> Evaluation:
    evaluation = db.query(Evaluation).options(joinedload(Evaluation.employee)).filter(
        Evaluation.id == evaluation_id
    ).first()
    if evaluation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evaluation not found")
    return evaluation


def _check_access(evaluation: Evaluation, user: AdminUser) -> None:
    if user.role in {"admin", "hr"}:
        return
    if user.role == "employee" and evaluation.employee.email == user.email:
        return
    if user.role == "supervisor" and evaluation.supervisor_id == user.id:
        return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot access this evaluation")


def _check_stage(evaluation: Evaluation, user: AdminUser, role: str) -> None:
    stage_by_role = {
        "employee": "self_eval",
        "supervisor": "supervisor_eval",
        "hr": "hr_finalize",
    }
    stage = stage_by_role[role]
    if role == "hr" and user.role == "admin":
        role_allowed = raci.user_can_act(stage, "admin")
    else:
        role_allowed = raci.user_can_act(stage, user.role)
    if role == "employee":
        role_allowed = role_allowed and user.role == "employee"
    elif role == "supervisor":
        role_allowed = role_allowed and user.role == "supervisor"
    elif role == "hr":
        role_allowed = role_allowed and user.role in {"hr", "admin"}
    if not role_allowed:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Only {role} reviewers can submit this stage")
    _check_access(evaluation, user)


def _save_feedback(
    db: Session,
    evaluation: Evaluation,
    user: AdminUser,
    relationship: str,
    submission: schemas.EvaluationStageSubmit,
) -> Feedback:
    feedback = db.query(Feedback).filter(
        Feedback.evaluation_id == evaluation.id,
        Feedback.reviewer_id == user.id,
    ).first()
    if feedback is None:
        feedback = Feedback(
            evaluation_id=evaluation.id,
            reviewer_id=user.id,
            reviewer_relationship=relationship,
        )
        db.add(feedback)
    feedback.reviewer_relationship = relationship
    feedback.ratings = [rating.model_dump() for rating in submission.dimensions]
    feedback.comment = submission.overall_comment
    return feedback


def _score_percentage(dimensions: List[schemas.DimensionScoreCreate]) -> float:
    score, percentage = crud.calculate_overall(dimensions)
    if score <= 0:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Ratings must have a positive total weight")
    return percentage


@router.post("/evaluations", response_model=schemas.EvaluationOut, status_code=status.HTTP_201_CREATED)
def create_evaluation(eval_data: schemas.EvaluationCreate, db: Session = Depends(get_db),
                      current_user: AdminUser = Depends(get_current_user)):
    if current_user.role not in {"admin", "hr", "supervisor"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only administrators and supervisors can provide HR scores")
    if eval_data.supervisor_id is not None:
        supervisor = db.query(AdminUser).filter(
            AdminUser.id == eval_data.supervisor_id,
            AdminUser.role == "supervisor",
            AdminUser.is_active.is_(True),
            AdminUser.is_approved.is_(True),
        ).first()
        if supervisor is None:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="The assigned supervisor account is invalid")
    if current_user.role == "supervisor" and eval_data.supervisor_id not in {None, current_user.id}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Supervisors can only assign themselves")
    db_eval = crud.create_evaluation(db, eval_data, created_by=current_user.email)
    if not db_eval:
        raise HTTPException(status_code=404, detail="Employee not found")
    commit_and_backup(db)
    return db_eval

@router.get("/employees/{employee_id}/evaluations", response_model=List[schemas.EvaluationOut])
def list_employee_evaluations(employee_id: int, db: Session = Depends(get_db),
                              current_user: AdminUser = Depends(get_current_user)):
    employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    if current_user.role == "employee" and employee.email != current_user.email:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot view another employee's evaluations")
    query = db.query(Evaluation).filter(Evaluation.employee_id == employee_id)
    if current_user.role == "supervisor":
        query = query.filter(Evaluation.supervisor_id == current_user.id)
    elif current_user.role not in {"admin", "hr", "employee"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot view evaluations")
    return query.order_by(Evaluation.evaluation_date.desc()).all()


@router.get("/evaluations/workflow/pending", response_model=List[schemas.EvaluationWorkflowItem])
def list_pending_workflow(db: Session = Depends(get_db), current_user: AdminUser = Depends(get_current_user)):
    query = db.query(Evaluation).join(Employee).options(joinedload(Evaluation.employee))
    if current_user.role == "supervisor":
        query = query.filter(Evaluation.supervisor_id == current_user.id,
                             Evaluation.status == EvaluationStatus.PENDING_SUPERVISOR.value)
    elif current_user.role in {"admin", "hr"}:
        query = query.filter(Evaluation.status == EvaluationStatus.PENDING_HR.value)
    elif current_user.role == "employee":
        query = query.filter(
            Employee.email == current_user.email,
            Evaluation.status == EvaluationStatus.DRAFT.value,
        )
    else:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot view evaluation workflows")
    return [
        schemas.EvaluationWorkflowItem(
            id=item.id,
            employee_id=item.employee_id,
            employee_name=item.employee.name,
            evaluation_date=item.evaluation_date,
            status=item.status,
        )
        for item in query.order_by(Evaluation.evaluation_date.desc()).all()
    ]


@router.post("/evaluations/{evaluation_id}/submit-self", response_model=schemas.EvaluationOut)
def submit_self_evaluation(
    evaluation_id: int, submission: schemas.EvaluationStageSubmit,
    db: Session = Depends(get_db), current_user: AdminUser = Depends(get_current_user),
):
    evaluation = _evaluation_or_404(db, evaluation_id)
    _check_stage(evaluation, current_user, "employee")
    if evaluation.status != EvaluationStatus.DRAFT.value:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This evaluation is no longer awaiting self-evaluation")
    evaluation.employee_self_rating = [rating.model_dump() for rating in submission.dimensions]
    evaluation.status = EvaluationStatus.PENDING_SUPERVISOR.value
    _save_feedback(db, evaluation, current_user, "Self", submission)
    commit_and_backup(db)
    db.refresh(evaluation)
    return evaluation


@router.post("/evaluations/{evaluation_id}/submit-supervisor", response_model=schemas.EvaluationOut)
def submit_supervisor_evaluation(
    evaluation_id: int, submission: schemas.EvaluationStageSubmit,
    db: Session = Depends(get_db), current_user: AdminUser = Depends(get_current_user),
):
    evaluation = _evaluation_or_404(db, evaluation_id)
    _check_stage(evaluation, current_user, "supervisor")
    if evaluation.status != EvaluationStatus.PENDING_SUPERVISOR.value:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This evaluation is not awaiting supervisor review")
    evaluation.supervisor_rating = [rating.model_dump() for rating in submission.dimensions]
    evaluation.status = EvaluationStatus.PENDING_HR.value
    _save_feedback(db, evaluation, current_user, "Supervisor", submission)
    commit_and_backup(db)
    db.refresh(evaluation)
    return evaluation


@router.post("/evaluations/{evaluation_id}/finalize", response_model=schemas.EvaluationOut)
def finalize_evaluation(
    evaluation_id: int, submission: schemas.EvaluationStageSubmit,
    db: Session = Depends(get_db), current_user: AdminUser = Depends(get_current_user),
):
    evaluation = _evaluation_or_404(db, evaluation_id)
    _check_stage(evaluation, current_user, "hr")
    if evaluation.status != EvaluationStatus.PENDING_HR.value:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This evaluation is not awaiting HR finalization")
    percentage = _score_percentage(submission.dimensions)
    evaluation.hr_final_rating = [rating.model_dump() for rating in submission.dimensions]
    evaluation.status = EvaluationStatus.COMPLETED.value
    evaluation.overall_percentage = percentage
    evaluation.overall_score = percentage / 20
    if submission.overall_comment is not None:
        evaluation.overall_comment = submission.overall_comment
    _save_feedback(db, evaluation, current_user, "HR", submission)
    commit_and_backup(db)
    db.refresh(evaluation)
    return evaluation


@router.post("/evaluations/{evaluation_id}/feedback", response_model=schemas.FeedbackOut,
             status_code=status.HTTP_201_CREATED)
def submit_feedback(
    evaluation_id: int, feedback_data: schemas.FeedbackCreate,
    db: Session = Depends(get_db), current_user: AdminUser = Depends(get_current_user),
):
    evaluation = _evaluation_or_404(db, evaluation_id)
    reviewer_role = {"Self": "employee", "Supervisor": "supervisor", "HR": "hr"}[feedback_data.relationship]
    _check_stage(evaluation, current_user, reviewer_role)
    submission = schemas.EvaluationStageSubmit(
        dimensions=feedback_data.ratings,
        overall_comment=feedback_data.comment,
    )
    feedback = _save_feedback(db, evaluation, current_user, feedback_data.relationship, submission)
    commit_and_backup(db)
    db.refresh(feedback)
    return feedback


@router.get("/feedback/aggregate", response_model=List[schemas.FeedbackAggregate])
def aggregate_feedback(db: Session = Depends(get_db), current_user: AdminUser = Depends(get_current_user)):
    if current_user.role not in {"admin", "hr"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only HR can view organization-wide feedback")
    submissions = db.query(Feedback).all()
    scores: dict[str, list[float]] = {"Self": [], "Supervisor": [], "HR": []}
    for submission in submissions:
        _, percentage = crud.calculate_overall(submission.ratings)
        if submission.reviewer_relationship in scores:
            scores[submission.reviewer_relationship].append(percentage)
    return [
        schemas.FeedbackAggregate(
            relationship=relationship,
            average_score=round(sum(values) / len(values), 1) if values else 0,
            response_count=len(values),
        )
        for relationship, values in scores.items()
    ]


@router.get("/evaluations/{evaluation_id}/feedback", response_model=List[schemas.FeedbackOut])
def get_evaluation_feedback(
    evaluation_id: int, db: Session = Depends(get_db), current_user: AdminUser = Depends(get_current_user),
):
    evaluation = _evaluation_or_404(db, evaluation_id)
    _check_access(evaluation, current_user)
    return db.query(Feedback).filter(Feedback.evaluation_id == evaluation_id).order_by(Feedback.submitted_at).all()


@router.get("/evaluations/{evaluation_id}/incentive", response_model=schemas.IncentiveResult)
def get_evaluation_incentive(
    evaluation_id: int,
    db: Session = Depends(get_db),
    current_user: AdminUser = Depends(get_current_user),
):
    if current_user.role not in {"admin", "hr"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Incentive details are restricted to HR and administrators")
    evaluation = _evaluation_or_404(db, evaluation_id)
    return calculate_bonus(evaluation.overall_percentage)

@router.get("/evaluations/{evaluation_id}", response_model=schemas.EvaluationOut)
def get_evaluation(evaluation_id: int, db: Session = Depends(get_db),
                   current_user: AdminUser = Depends(get_current_user)):
    db_eval = _evaluation_or_404(db, evaluation_id)
    _check_access(db_eval, current_user)
    return db_eval