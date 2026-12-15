from app.crud import create_admin_user
from app import models
from datetime import date


def login(client, email):
    response = client.post(
        "/api/auth/login",
        json={"email": email, "password": "password"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def setup_rbac(client, db_session):
    admin = db_session.query(models.AdminUser).filter(models.AdminUser.email == "admin@wps.com").first()
    hr = create_admin_user(db_session, "hr@wps.com", "password", "HR", role="hr")
    supervisor = create_admin_user(db_session, "supervisor@wps.com", "password", "Supervisor", role="supervisor")
    emp1 = create_admin_user(db_session, "mathabiso.rapholo@wps.com", "password", "Mathabiso", role="employee")
    emp2 = create_admin_user(db_session, "manako.monare@wps.com", "password", "Manako", role="employee")

    employee1 = models.Employee(
        name="Mathabiso Rapholo",
        email="mathabiso.rapholo@wps.com",
        department="Operations",
        job_title="Analyst",
        supervisor_id=supervisor.id,
    )
    employee2 = models.Employee(
        name="Manako Monare",
        email="manako.monare@wps.com",
        department="Finance",
        job_title="Analyst",
        supervisor_id=supervisor.id,
    )
    outsider = models.Employee(
        name="Outsider",
        email="outsider@example.com",
        department="Audit",
        job_title="Auditor",
        supervisor_id=None,
    )
    db_session.add_all([employee1, employee2, outsider])
    db_session.commit()
    db_session.refresh(employee1)
    db_session.refresh(employee2)
    db_session.refresh(outsider)

    plan1 = models.Workplan(employee_id=employee1.id, title="Team Plan", period="2026", tasks=["One"])
    outsider_plan = models.Workplan(employee_id=outsider.id, title="Outsider Plan", period="2026", tasks=["Outsider task"])
    db_session.add_all([plan1, outsider_plan])
    db_session.commit()
    db_session.refresh(plan1)
    db_session.refresh(outsider_plan)

    evaluation = models.Evaluation(
        employee_id=employee1.id,
        evaluation_date=date(2026, 12, 1),
        overall_score=4,
        overall_percentage=80,
        overall_comment="Good",
        created_by=hr.email,
        status="Completed",
        supervisor_id=supervisor.id,
    )
    outsider_evaluation = models.Evaluation(
        employee_id=outsider.id,
        evaluation_date=date(2026, 12, 1),
        overall_score=3,
        overall_percentage=60,
        overall_comment="",
        created_by=hr.email,
        status="Completed",
        supervisor_id=None,
    )
    db_session.add_all([evaluation, outsider_evaluation])
    db_session.commit()
    db_session.refresh(evaluation)
    db_session.refresh(outsider_evaluation)
    return admin, hr, supervisor, employee1, employee2, outsider, plan1, outsider_plan, evaluation


def test_employee_and_supervisor_employee_scope(client, db_session):
    _, _, supervisor, employee1, employee2, outsider, _, _, _ = setup_rbac(client, db_session)
    emp_headers = login(client, "mathabiso.rapholo@wps.com")
    sup_headers = login(client, "supervisor@wps.com")

    own = client.get("/api/employees", headers=emp_headers)
    assert own.status_code == 200
    assert len(own.json()) == 1
    assert own.json()[0]["email"] == "mathabiso.rapholo@wps.com"
    assert client.get(f"/api/employees/{employee2.id}", headers=emp_headers).status_code == 403

    team = client.get("/api/employees", headers=sup_headers)
    assert team.status_code == 200
    assert {item["email"] for item in team.json()} == {
        "mathabiso.rapholo@wps.com",
        "manako.monare@wps.com",
    }
    assert client.get(f"/api/employees/{outsider.id}", headers=sup_headers).status_code == 403


def test_workplan_and_report_scope(client, db_session):
    _, _, supervisor, employee1, employee2, outsider, plan1, outsider_plan, _ = setup_rbac(client, db_session)
    emp_headers = login(client, "mathabiso.rapholo@wps.com")
    sup_headers = login(client, "supervisor@wps.com")

    own = client.get("/api/workplans", headers=emp_headers)
    assert own.status_code == 200
    assert all(item["employee_id"] == employee1.id for item in own.json())
    assert client.post("/api/workplans", headers=emp_headers, json={
        "employee_id": employee1.id,
        "title": "Forbidden",
        "period": "2026",
        "tasks": [{"title": "One"}],
    }).status_code == 403

    team = client.get("/api/workplans", headers=sup_headers)
    assert team.status_code == 200
    assert all(item["employee_id"] in {employee1.id, employee2.id} for item in team.json())
    assert client.post("/api/workplans", headers=sup_headers, json={
        "employee_id": employee1.id,
        "title": "Team workplan",
        "period": "2026",
        "tasks": [{"title": "One"}],
    }).status_code == 201
    assert client.post("/api/workplans", headers=sup_headers, json={
        "employee_id": outsider.id,
        "title": "Forbidden workplan",
        "period": "2026",
        "tasks": [{"title": "One"}],
    }).status_code == 403

    report = client.post("/api/reports", headers=emp_headers, json={
        "workplan_id": outsider_plan.id,
        "summary": "This report belongs to another employee.",
        "completed_tasks": ["Outsider task"],
    })
    assert report.status_code == 403


def test_dashboard_and_sensitive_routes(client, db_session):
    admin, hr, supervisor, employee1, employee2, outsider, _, _, evaluation = setup_rbac(client, db_session)
    emp_headers = login(client, "mathabiso.rapholo@wps.com")
    sup_headers = login(client, "supervisor@wps.com")
    hr_headers = login(client, "hr@wps.com")
    admin_headers = login(client, "admin@wps.com")

    employee_dashboard = client.get("/api/dashboard/summary", headers=emp_headers)
    assert employee_dashboard.json()["total_employees"] == 1
    supervisor_dashboard = client.get("/api/dashboard/summary", headers=sup_headers)
    assert supervisor_dashboard.json()["total_employees"] == 2
    admin_dashboard = client.get("/api/dashboard/summary", headers=admin_headers)
    assert admin_dashboard.json()["total_employees"] == 3

    assert client.get(f"/api/evaluations/{evaluation.id}", headers=emp_headers).status_code == 200
    assert client.get(f"/api/evaluations/{evaluation.id}/incentive", headers=emp_headers).status_code == 403
    assert client.get(f"/api/evaluations/{evaluation.id}/incentive", headers=sup_headers).status_code == 403
    assert client.get(f"/api/evaluations/{evaluation.id}/incentive", headers=hr_headers).status_code == 200
    assert client.get(f"/api/evaluations/{evaluation.id}/incentive", headers=admin_headers).status_code == 200

    assert client.get("/api/settings", headers=emp_headers).status_code == 403
    assert client.get("/api/settings", headers=sup_headers).status_code == 403
    assert client.get("/api/settings", headers=hr_headers).status_code == 200
    assert client.get("/api/settings", headers=admin_headers).status_code == 200
    assert client.put("/api/settings", headers=hr_headers, json={
        "firm_name": "WPS",
        "deployment_mode": "lan",
        "server_url": None,
    }).status_code == 403
    assert client.put("/api/settings", headers=admin_headers, json={
        "firm_name": "WPS",
        "deployment_mode": "lan",
        "server_url": None,
    }).status_code == 200

    assert client.get("/api/auth/accounts", headers=emp_headers).status_code == 403
    assert client.get("/api/auth/accounts", headers=sup_headers).status_code == 403
    assert client.get("/api/auth/accounts", headers=hr_headers).status_code == 403
    assert client.get("/api/auth/accounts", headers=admin_headers).status_code == 200
