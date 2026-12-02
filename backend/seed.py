from datetime import date

from sqlalchemy.orm import Session

from app import crud, models, schemas
from app.database import Base, SessionLocal, engine


SAMPLE_EMPLOYEES = [
    {
        "name": "Amara Ndlovu",
        "email": "amara.ndlovu@example.com",
        "department": "Operations",
        "job_title": "Operations Manager",
        "plan": "Service Delivery Improvement",
        "tasks": [
            "Map the customer onboarding process",
            "Reduce first-response time by 15%",
            "Publish a weekly service dashboard",
            "Coach the support team on escalation handling",
        ],
        "completed": [0, 1, 2],
        "summary": "Mapped onboarding delays, improved response times, and launched a weekly dashboard for service leads.",
        "scores": [4, 4, 5, 4, 4],
    },
    {
        "name": "Daniel Maseko",
        "email": "daniel.maseko@example.com",
        "department": "Finance",
        "job_title": "Financial Analyst",
        "plan": "Quarterly Forecast Accuracy",
        "tasks": [
            "Reconcile departmental forecast inputs",
            "Document variance assumptions",
            "Deliver the monthly forecast pack",
            "Present sensitivity analysis to leadership",
        ],
        "completed": [0, 1, 2],
        "summary": "Completed reconciliations and delivered the forecast pack; leadership sensitivity analysis is planned for the next cycle.",
        "scores": [4, 4, 3, 5, 4],
    },
    {
        "name": "Priya Naidoo",
        "email": "priya.naidoo@example.com",
        "department": "People & Culture",
        "job_title": "HR Business Partner",
        "plan": "Employee Experience Programme",
        "tasks": [
            "Review onboarding feedback",
            "Run two manager listening sessions",
            "Publish an employee experience action plan",
            "Measure action-plan adoption",
        ],
        "completed": [0, 1, 2, 3],
        "summary": "Gathered onboarding feedback, completed manager sessions, and tracked adoption of the resulting action plan.",
        "scores": [5, 4, 5, 4, 5],
    },
    {
        "name": "Lebo Khumalo",
        "email": "lebo.khumalo@example.com",
        "department": "Digital Services",
        "job_title": "Business Systems Specialist",
        "plan": "Workflow Automation Rollout",
        "tasks": [
            "Identify high-volume manual workflows",
            "Pilot the expense approval automation",
            "Prepare user guidance and training",
            "Review adoption and exception rates",
        ],
        "completed": [0, 1],
        "summary": "Identified high-volume workflows and piloted expense approvals; training materials are in progress.",
        "scores": [3, 4, 4, 5, 3],
    },
    {
        "name": "Sofia van der Merwe",
        "email": "sofia.vandermerwe@example.com",
        "department": "Client Services",
        "job_title": "Client Success Lead",
        "plan": "Strategic Account Retention",
        "tasks": [
            "Complete health reviews for priority accounts",
            "Coordinate renewal plans with account owners",
            "Resolve open service escalations",
            "Share a retention risk summary with leadership",
        ],
        "completed": [0, 1, 2],
        "summary": "Completed priority-account health reviews and coordinated renewals; one remaining risk summary is due next month.",
        "scores": [4, 5, 4, 4, 4],
    },
]

DIMENSIONS = [
    "Outcomes and Impact",
    "Communication and responsiveness",
    "Collaboration and team Engagement",
    "Use of Digital Tools",
    "Autonomy and self Management",
]


def seed_demo_data(db: Session) -> dict[str, int]:
    seeded = {"employees": 0, "workplans": 0, "reports": 0, "hr_scores": 0}
    for index, sample in enumerate(SAMPLE_EMPLOYEES):
        employee = db.query(models.Employee).filter(models.Employee.email == sample["email"]).first()
        if not employee:
            employee = models.Employee(
                name=sample["name"],
                email=sample["email"],
                department=sample["department"],
                job_title=sample["job_title"],
            )
            db.add(employee)
            db.flush()
            seeded["employees"] += 1

        workplan = (
            db.query(models.Workplan)
            .filter(
                models.Workplan.employee_id == employee.id,
                models.Workplan.title == sample["plan"],
                models.Workplan.period == "2026 Q4",
            )
            .first()
        )
        if not workplan:
            workplan = models.Workplan(
                employee_id=employee.id,
                title=sample["plan"],
                period="2026 Q4",
                tasks=sample["tasks"],
            )
            db.add(workplan)
            db.flush()
            seeded["workplans"] += 1

        if not workplan.report:
            db.add(
                models.Report(
                    workplan_id=workplan.id,
                    summary=sample["summary"],
                    completed_tasks=[sample["tasks"][task_index] for task_index in sample["completed"]],
                )
            )
            seeded["reports"] += 1

        existing_score = (
            db.query(models.Evaluation)
            .filter(
                models.Evaluation.employee_id == employee.id,
                models.Evaluation.created_by == "WPS sample seed",
            )
            .first()
        )
        if not existing_score:
            evaluation = schemas.EvaluationCreate(
                employee_id=employee.id,
                evaluation_date=date(2026, 11, 30),
                overall_comment="Sample supervisor review for demonstration purposes.",
                dimensions=[
                    schemas.DimensionScoreCreate(
                        dimension_name=dimension,
                        score=sample["scores"][dimension_index],
                    )
                    for dimension_index, dimension in enumerate(DIMENSIONS)
                ],
            )
            crud.create_evaluation(db, evaluation, created_by="WPS sample seed")
            seeded["hr_scores"] += 1

    db.commit()
    return seeded


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        counts = seed_demo_data(db)
    print(
        "WPS sample data ready: "
        + ", ".join(f"{count} {name} added" for name, count in counts.items())
    )


if __name__ == "__main__":
    main()
