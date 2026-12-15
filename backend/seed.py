import sys
from pathlib import Path
from datetime import date

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sqlalchemy.orm import Session
from app import crud, models, schemas
from app.database import Base, SessionLocal, engine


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


def seed_demo_data(db: Session) -> dict:
    seeded = {"employees": 0, "evaluations": 0, "dimensions": 0}

    old_samples = db.query(models.Employee).filter(models.Employee.email.like("%@example.com")).all()
    for emp in old_samples:
        db.delete(emp)
    if old_samples:
        db.flush()

    for index, sample in enumerate(CLIENT_EMPLOYEES, start=1):
        email = f"employee{index}@wps.com"
        employee = db.query(models.Employee).filter(models.Employee.email == email).first()
        if not employee:
            employee = models.Employee(
                name=sample["name"], email=email,
                department="Operations", job_title="Associate",
            )
            db.add(employee)
            db.flush()
            seeded["employees"] += 1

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

    db.commit()
    return seeded


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        counts = seed_demo_data(db)
    print("WPS client data seeded:", counts)


if __name__ == "__main__":
    main()