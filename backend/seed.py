import sys
import re
from pathlib import Path
from datetime import date

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sqlalchemy.orm import Session
from app import crud, models, schemas
from app.database import Base, SessionLocal, engine
from app.security import get_password_hash


CLIENT_EMPLOYEES = [
    {"name": "Mrs. Mathabiso Rapholo",     "scores": [4, 4, 4, 4, 4, 4, 4, 3, 3]},
    {"name": "Mrs. Manako Monare",         "scores": [4, 4, 4, 4, 5, 4, 4, 3, 3]},
    {"name": "Ms. Mats'eliso Mosoloane",   "scores": [4, 3, 3, 3, 4, 3, 3, 3, 3]},
    {"name": "Mr. Tebello Moeketsi",        "scores": [4, 3, 3, 3, 4, 2, 4, 3, 3]},
    {"name": "Mr.Ts'epo Mojela",           "scores": [4, 4, 5, 4, 4, 3, 4, 3, 4]},
    {"name": "Mrs. Manthateng 'Mako",      "scores": [5, 4, 5, 4, 5, 4, 4, 5, 5]},
    {"name": "Ms. Pulane Seetane",         "scores": [4, 3, 4, 3, 4, 3, 3, 4, 4]},
    {"name": "Ms. Moleboheng Moorosi",     "scores": [3, 2, 4, 4, 2, 3, 2, 3, 3]},
    {"name": "Mr. Mahlomola Matete",       "scores": [4, 3, 4, 3, 3, 3, 3, 3, 4]},
    {"name": "Ms. Mabafokeng",             "scores": [3, 4, 3, 3, 3, 3, 3, 3, 4]},
    {"name": "Mr. Tlhao Nts'oane",         "scores": [3, 4, 4, 3, 3, 3, 3, 4, 3]},
]

DIMENSIONS = [
    "Outcomes & Impact",
    "Communication & Responsiveness",
    "Collaboration & Team Engagement",
    "Use of Digital Tools",
    "Autonomy & Self-Management",
    "Learning, Growth, Application & Feedback",
    "Problem solving skills",
    "Decision making skills",
    "Adaptability to change",
    "Innovation & Resourcefulness",
]

SEED_PASSWORD = "password"


def email_slug(name: str) -> str:
    cleaned = re.sub(r"^(mr|mrs|ms|miss|dr)\.?\s+", "", name.strip(), flags=re.IGNORECASE)
    cleaned = cleaned.replace("'", "").replace("’", "")
    cleaned = cleaned.lower()
    cleaned = re.sub(r"[^a-z0-9]+", ".", cleaned)
    cleaned = re.sub(r"\.+", ".", cleaned).strip(".")
    return cleaned


def seed_demo_data(db: Session) -> dict:
    seeded = {"employees": 0, "evaluations": 0, "dimensions": 0}

    for email, role, full_name in [
        ("admin@wps.com", "admin", "Admin"),
        ("hr@wps.com", "hr", "HR Manager"),
        ("supervisor@wps.com", "supervisor", "Supervisor"),
    ]:
        user = db.query(models.AdminUser).filter(models.AdminUser.email == email).first()
        if user is None:
            user = models.AdminUser(email=email)
            db.add(user)
        user.full_name = full_name
        user.role = role
        user.is_approved = True
        user.is_active = True
        user.hashed_password = get_password_hash(SEED_PASSWORD)
    db.flush()
    supervisor = db.query(models.AdminUser).filter(models.AdminUser.email == "supervisor@wps.com").first()

    old_samples = db.query(models.Employee).filter(models.Employee.email.like("%@example.com")).all()
    for emp in old_samples:
        db.delete(emp)
    if old_samples:
        db.flush()

    for user in db.query(models.AdminUser).filter(models.AdminUser.email.like("employee%@wps.com")).all():
        feedback_count = db.query(models.Feedback).filter(models.Feedback.reviewer_id == user.id).count() if hasattr(models, "Feedback") else 0
        if feedback_count:
            user.is_active = False
        else:
            db.delete(user)
    old_seed_employees = db.query(models.Employee).filter(models.Employee.email.like("employee%@wps.com")).all()
    for employee in old_seed_employees:
        db.delete(employee)
    db.flush()

    for index, sample in enumerate(CLIENT_EMPLOYEES, start=1):
        email = f"{email_slug(sample['name'])}@wps.com"
        employee = db.query(models.Employee).filter(models.Employee.email == email).first()
        if not employee:
            employee = models.Employee(
                name=sample["name"], email=email,
                department="Operations", job_title="Associate",
            )
            db.add(employee)
            db.flush()
            seeded["employees"] += 1

        employee.branch = "Maseru"
        employee.supervisor_id = supervisor.id

        employee_account = db.query(models.AdminUser).filter(models.AdminUser.email == email).first()
        if employee_account is None:
            employee_account = models.AdminUser(email=email)
            db.add(employee_account)
        employee_account.full_name = employee.name
        employee_account.role = "employee"
        employee_account.is_approved = True
        employee_account.is_active = True
        employee_account.hashed_password = get_password_hash(SEED_PASSWORD)
        db.flush()

        scores = list(sample["scores"])
        innovation_score = max(1, min(5, round(sum(scores) / len(scores))))
        scores.append(innovation_score)

        old_seed_evaluations = (
            db.query(models.Evaluation)
            .filter(
                models.Evaluation.employee_id == employee.id,
                models.Evaluation.created_by == "WPS client seed",
            )
            .all()
        )
        for old_evaluation in old_seed_evaluations:
            db.delete(old_evaluation)
        if old_seed_evaluations:
            db.flush()

        evaluation = schemas.EvaluationCreate(
            employee_id=employee.id,
            evaluation_date=date.today(),
            overall_comment="Imported from WPS Master Sheet (3-month review).",
            supervisor_id=supervisor.id,
            dimensions=[
                schemas.DimensionScoreCreate(
                    dimension_name=DIMENSIONS[i],
                    score=scores[i],
                )
                for i in range(len(DIMENSIONS))
            ],
        )
        crud.create_evaluation(db, evaluation, created_by="WPS client seed")
        seeded["evaluations"] += 1
        seeded["dimensions"] += len(DIMENSIONS)

    mathabiso = db.query(models.Employee).filter(models.Employee.email == "mathabiso.rapholo@wps.com").first()
    manako = db.query(models.Employee).filter(models.Employee.email == "manako.monare@wps.com").first()
    if mathabiso:
        plan = db.query(models.Workplan).filter(
            models.Workplan.employee_id == mathabiso.id,
            models.Workplan.title == "Client Service Improvement",
            models.Workplan.period == "2026 Q4",
        ).first()
        if plan is None:
            plan = models.Workplan(
                employee_id=mathabiso.id,
                title="Client Service Improvement",
                period="2026 Q4",
                tasks=[
                    {"title": "Review client service records", "owner_role": "employee", "status": "Complete", "kpi": "100% records reviewed", "action": "Complete service record review"},
                    {"title": "Improve response turnaround", "owner_role": "employee", "status": "In Progress", "kpi": "Response within 24 hours", "action": "Coach team on response SLAs"},
                    {"title": "Publish monthly service dashboard", "owner_role": "supervisor", "status": "Not Started", "kpi": "Dashboard published monthly", "action": "Configure leadership dashboard"},
                ],
            )
            db.add(plan)
    if manako:
        plan = db.query(models.Workplan).filter(
            models.Workplan.employee_id == manako.id,
            models.Workplan.title == "Finance Controls",
            models.Workplan.period == "2026 Q4",
        ).first()
        if plan is None:
            plan = models.Workplan(
                employee_id=manako.id,
                title="Finance Controls",
                period="2026 Q4",
                tasks=[
                    {"title": "Reconcile monthly controls", "owner_role": "employee", "status": "In Progress", "kpi": "100% reconciled", "action": "Complete control reconciliation"},
                    {"title": "Resolve open exceptions", "owner_role": "employee", "status": "Blocked", "kpi": "All exceptions resolved", "action": "Escalate exceptions", "challenge": "Source evidence unavailable", "resolution": "Coordinate with department owners"},
                ],
            )
            db.add(plan)

    db.commit()
    return seeded


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        counts = seed_demo_data(db)
    print("WPS client data seeded:", counts)


if __name__ == "__main__":
    main()