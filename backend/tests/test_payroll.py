from datetime import date

from app import models
from app.crud import create_admin_user
from app.payroll import calculate_paye, calculate_payroll_item, generate_payroll_run


def test_calculate_paye():
    assert calculate_paye(0) == 0
    assert calculate_paye(5000) == 0
    assert calculate_paye(10000) == 1454.0
    assert calculate_paye(20000) == 4454.0


def test_calculate_payroll_item(db_session):
    employee = models.Employee(
        name="Payroll Employee",
        email="payroll@example.com",
        department="Finance",
        job_title="Analyst",
        base_salary=10000,
        pension_rate=0.05,
    )
    db_session.add(employee)
    db_session.commit()
    db_session.refresh(employee)
    evaluation = models.Evaluation(
        employee_id=employee.id,
        evaluation_date=date.today(),
        overall_score=4,
        overall_percentage=80,
        overall_comment="",
        created_by="hr@wps.com",
        status=models.EvaluationStatus.COMPLETED.value,
    )
    db_session.add(evaluation)
    db_session.commit()
    db_session.refresh(evaluation)

    item = calculate_payroll_item(db_session, employee, "2026-12", evaluation)
    assert item["bonus_percentage"] == 35.0
    assert item["bonus_amount"] == 3500.0
    assert item["gross_pay"] == 13500.0
    assert item["pension"] == 675.0
    assert item["net_pay"] == item["gross_pay"] - item["pension"] - item["paye_tax"]


def test_generate_payroll_run_is_idempotent(db_session):
    employee = models.Employee(
        name="Payroll Employee",
        email="payroll2@example.com",
        department="Operations",
        job_title="Associate",
        base_salary=12000,
        pension_rate=0.05,
    )
    db_session.add(employee)
    db_session.commit()

    first = generate_payroll_run(db_session, "2026-12", "admin@wps.com")
    second = generate_payroll_run(db_session, "2026-12", "admin@wps.com")
    assert first.id == second.id
    assert db_session.query(models.PayrollItem).filter(
        models.PayrollItem.payroll_run_id == first.id
    ).count() == 1


def test_payroll_rbac(client, db_session):
    create_admin_user(db_session, "hr@wps.com", "password", "HR", role="hr")
    employee_account = create_admin_user(
        db_session, "payroll.employee@wps.com", "password", "Employee", role="employee"
    )

    def login(email):
        response = client.post("/api/auth/login", json={"email": email, "password": "password"})
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    employee_headers = login("payroll.employee@wps.com")
    hr_headers = login("hr@wps.com")
    assert client.get("/api/payroll/runs", headers=employee_headers).status_code == 403
    assert client.post("/api/payroll/runs", headers=employee_headers, json={"period": "2026-12"}).status_code == 403
    assert client.get("/api/payroll/runs", headers=hr_headers).status_code == 200
