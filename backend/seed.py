import sys
import re
from pathlib import Path
from datetime import date

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sqlalchemy.orm import Session
from app import crud, models, schemas
from app.database import Base, SessionLocal, engine
from app.security import get_password_hash
from app.payroll import generate_payroll_run


CLIENT_EMPLOYEES = [
    {"name": "Mrs. Mathabiso Rapholo", "email": "mathabiso.rapholo@wps.com",
     "self_scores": [5,5,5,4.5,5,4.5,4,4,4,4],
     "supervisor_scores": [5,4,5,5,4,4,3.5,4,4,4],
     "hr_scores": [5,5,5,4.5,4,4.5,4,4,4,4]},
    {"name": "Mrs. Manako Monare", "email": "manako.monare@wps.com",
     "self_scores": [4,2,4,5,4,4,4,3,3,2],
     "supervisor_scores": [4,4,5,5,3.5,4,3.5,4,4,4],
     "hr_scores": [5,5,5,4.5,3.5,4.5,4,4,4,4]},
    {"name": "Ms. Mats'eliso Mosoloane", "email": "matseliso.mosoloane@wps.com",
     "self_scores": [3,4,3,4,4,4,2,3,5,3],
     "supervisor_scores": [4,3.5,4.5,4.5,4.5,4,3.5,4,4,3],
     "hr_scores": [4,3,4,3,4,3,3,3,3,3]},
    {"name": "Mr. Tebello Moeketsi", "email": "tebello.moeketsi@wps.com",
     "self_scores": [3,4,5,3,4,3.5,4,4,4,4],
     "supervisor_scores": [3.5,4,4,3,3,2,4,3.5,3,3.5],
     "hr_scores": [3,4,3,2.5,3,2.5,4,3,3,3]},
    {"name": "Mr.Ts'epo Mojela", "email": "tsepo.mojela@wps.com",
     "self_scores": [5,4,4,4,4,3,5,4,4,5],
     "supervisor_scores": [3,4,4,3,4,2,4,4,4,2],
     "hr_scores": [3,4,4,3,4,2,4,4,4,2]},
    {"name": "Mrs. Manthateng 'Mako", "email": "manthateng.mako@wps.com",
     "self_scores": [4,3,5,4,4,4,3.5,3.5,4,3.5],
     "supervisor_scores": [4,3.5,4.5,4,4,4,4,4,4,4],
     "hr_scores": [4,3.5,4.5,4,4,4,4,4,4,4]},
    {"name": "Ms. Pulane Seetane", "email": "pulane.seetane@wps.com",
     "self_scores": [4,4,4,4,4,4,4,4,4,4],
     "supervisor_scores": [4,4,4,3,4,3,4,4,3,4],
     "hr_scores": [4,4,4,3,4,2.5,3.5,3,3.5,2]},
    {"name": "Ms. Moleboheng Moorosi", "email": "moleboheng.moorosi@wps.com",
     "self_scores": [4,4,5,4,3,4,3,3,4,3],
     "supervisor_scores": [4,3,4,3,3,4,3,3,4,4],
     "hr_scores": [3,4,4,3,3,4,3,2,3,2]},
    {"name": "Mr. Mahlomola Matete", "email": "mahlomola.matete@wps.com",
     "self_scores": [5,4,4,5,5,4,5,4,5,4],
     "supervisor_scores": [5,4,4,5,5,5,5,4,4,5],
     "hr_scores": [5,4,4,5,4,4,3,3,4,5]},
    {"name": "Ms. Mabafokeng Motaung", "email": "mabafokeng.motaung@wps.com",
     "self_scores": [3,5,5,4,5,2,1,4,2,1],
     "supervisor_scores": [3,3,4,3,3,3,3,3,3,3],
     "hr_scores": [3,3,2,2,2,3,2,2,4,2]},
    {"name": "Mr. Tlhao Nts'oane", "email": "tlhao.ntsoane@wps.com",
     "self_scores": [3,4,5,3,4,5,3,3,3.5,2],
     "supervisor_scores": [4,3,4,2,3.5,4,3,3,3,2],
     "hr_scores": [3,3,4,2,3,4,2,2,3,2]},
]

DIMENSIONS = [
    "Outcomes & Impact",
    "Communication & Responsiveness",
    "Collaboration & Team Engagement",
    "Use of Digital Tools",
    "Autonomy & Self-Management",
    "Learning, Growth, Application and Feedback",
    "Problem solving skills",
    "Decision making skills",
    "Adaptability to change",
    "Creativity and Innovation",
]

SEED_SALARIES = {
    "mathabiso.rapholo@wps.com": 18000.0,
    "manako.monare@wps.com": 17500.0,
    "matseliso.mosoloane@wps.com": 14000.0,
    "tebello.moeketsi@wps.com": 13000.0,
    "tsepo.mojela@wps.com": 14000.0,
    "manthateng.mako@wps.com": 16000.0,
    "pulane.seetane@wps.com": 13500.0,
    "moleboheng.moorosi@wps.com": 13000.0,
    "mahlomola.matete@wps.com": 17000.0,
    "mabafokeng.motaung@wps.com": 12000.0,
    "tlhao.ntsoane@wps.com": 12500.0,
}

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
    hr_user = db.query(models.AdminUser).filter(models.AdminUser.email == "hr@wps.com").first()

    old_samples = db.query(models.Employee).filter(models.Employee.email.like("%@example.com")).all()
    for emp in old_samples:
        db.delete(emp)
    if old_samples:
        db.flush()

    for payroll_run in db.query(models.PayrollRun).filter(models.PayrollRun.created_by == "WPS client seed").all():
        db.delete(payroll_run)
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

    for email in ["makhakhe.keizer@wps.com", "mabafokeng@wps.com"]:
        old_user = db.query(models.AdminUser).filter(models.AdminUser.email == email).first()
        if old_user:
            feedback_count = db.query(models.Feedback).filter(models.Feedback.reviewer_id == old_user.id).count() if hasattr(models, "Feedback") else 0
            if feedback_count:
                old_user.is_active = False
            else:
                db.delete(old_user)
        old_employee = db.query(models.Employee).filter(models.Employee.email == email).first()
        if old_employee:
            db.delete(old_employee)
    db.flush()

    for index, sample in enumerate(CLIENT_EMPLOYEES, start=1):
        email = sample.get("email") or f"{email_slug(sample['name'])}@wps.com"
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
        employee.base_salary = SEED_SALARIES.get(email, 0.0)
        employee.pension_rate = 0.05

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
            overall_comment="Imported from WPS Master Sheet V1 (3-month review).",
            supervisor_id=supervisor.id,
            dimensions=[
                schemas.DimensionScoreCreate(
                    dimension_name=DIMENSIONS[i],
                    score=sample["hr_scores"][i],
                )
                for i in range(len(DIMENSIONS))
            ],
        )
        db_evaluation = crud.create_evaluation(db, evaluation, created_by="WPS client seed")
        db_evaluation.status = models.EvaluationStatus.COMPLETED.value
        db_evaluation.supervisor_id = supervisor.id
        db_evaluation.employee_self_rating = [
            {"dimension_name": DIMENSIONS[i], "score": sample["self_scores"][i], "weight": 1.0}
            for i in range(len(DIMENSIONS))
        ]
        db_evaluation.supervisor_rating = [
            {"dimension_name": DIMENSIONS[i], "score": sample["supervisor_scores"][i], "weight": 1.0}
            for i in range(len(DIMENSIONS))
        ]
        db_evaluation.hr_final_rating = [
            {"dimension_name": DIMENSIONS[i], "score": sample["hr_scores"][i], "weight": 1.0}
            for i in range(len(DIMENSIONS))
        ]
        db_evaluation.overall_comment = "Imported from WPS Master Sheet V1 (3-month review)."

        feedback_rows = [
            ("Self", employee_account, db_evaluation.employee_self_rating, "Self assessment imported from WPS Master Sheet."),
            ("Supervisor", supervisor, db_evaluation.supervisor_rating, "Supervisor assessment imported from WPS Master Sheet."),
            ("HR", hr_user, db_evaluation.hr_final_rating, "HR final assessment imported from WPS Master Sheet."),
        ]
        for relationship, reviewer, ratings, comment in feedback_rows:
            db.add(models.Feedback(
                evaluation_id=db_evaluation.id,
                reviewer_id=reviewer.id,
                reviewer_relationship=relationship,
                ratings=ratings,
                comment=comment,
            ))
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

    db.flush()
    generate_payroll_run(db, date.today().strftime("%Y-%m"), "WPS client seed")
    db.commit()
    return seeded


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        counts = seed_demo_data(db)
    print("WPS client data seeded:", counts)


if __name__ == "__main__":
    main()