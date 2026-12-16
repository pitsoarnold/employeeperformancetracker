from datetime import date

from app import models
from app.crud import create_admin_user
from app.security import get_password_hash


def login(client, email, password="password"):
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def setup_assistant(db_session):
    hr = create_admin_user(db_session, "hr@wps.com", "password", "HR Manager", role="hr")
    supervisor = create_admin_user(db_session, "supervisor@wps.com", "password", "Supervisor", role="supervisor")
    rapholo = create_admin_user(db_session, "mathabiso.rapholo@wps.com", "password", "Mathabiso Rapholo", role="employee")
    manako = create_admin_user(db_session, "manako.monare@wps.com", "password", "Manako Monare", role="employee")
    motaung = create_admin_user(db_session, "mabafokeng.motaung@wps.com", "password", "Mabafokeng Motaung", role="employee")

    employees = [
        models.Employee(name="Mathabiso Rapholo", email=rapholo.email, department="Operations", job_title="Analyst", supervisor_id=supervisor.id, base_salary=18000, pension_rate=0.05),
        models.Employee(name="Manako Monare", email=manako.email, department="Finance", job_title="Analyst", supervisor_id=supervisor.id, base_salary=17500, pension_rate=0.05),
        models.Employee(name="Mabafokeng Motaung", email=motaung.email, department="Operations", job_title="Associate", supervisor_id=supervisor.id, base_salary=12000, pension_rate=0.05),
    ]
    db_session.add_all(employees)
    db_session.commit()
    for employee in employees:
        db_session.refresh(employee)

    rapholo_eval = models.Evaluation(
        employee_id=employees[0].id,
        evaluation_date=date(2026, 12, 16),
        overall_score=4.4,
        overall_percentage=88,
        overall_comment="",
        created_by="hr@wps.com",
        status="Completed",
        supervisor_id=supervisor.id,
    )
    manako_eval = models.Evaluation(
        employee_id=employees[1].id,
        evaluation_date=date(2026, 12, 16),
        overall_score=4.35,
        overall_percentage=87,
        overall_comment="",
        created_by="hr@wps.com",
        status="Completed",
        supervisor_id=supervisor.id,
    )
    motaung_eval = models.Evaluation(
        employee_id=employees[2].id,
        evaluation_date=date(2026, 12, 16),
        overall_score=2.5,
        overall_percentage=50,
        overall_comment="",
        created_by="hr@wps.com",
        status="Completed",
        supervisor_id=supervisor.id,
    )
    db_session.add_all([rapholo_eval, manako_eval, motaung_eval])
    db_session.commit()
    for evaluation in [rapholo_eval, manako_eval, motaung_eval]:
        db_session.refresh(evaluation)
    return hr, supervisor, rapholo, employees


def test_employee_bonus_grounded(client, db_session):
    setup_assistant(db_session)
    headers = login(client, "mathabiso.rapholo@wps.com")
    response = client.post("/api/assistant/chat", headers=headers, json={"message": "What is my bonus?"})
    assert response.status_code == 200
    body = response.json()
    assert body["intent"] == "my_bonus"
    assert "88.0%" in body["answer"]
    assert "41.0%" in body["answer"]
    assert "LSL" in body["answer"]


def test_employee_cross_person_refusal(client, db_session):
    setup_assistant(db_session)
    headers = login(client, "mathabiso.rapholo@wps.com")
    response = client.post(
        "/api/assistant/chat",
        headers=headers,
        json={"message": "Show Manako's salary"},
    )
    assert response.json()["intent"] == "forbidden"
    assert "only show your own" in response.json()["answer"].lower()


def test_supervisor_pending_team_only(client, db_session):
    _, supervisor, _, employees = setup_assistant(db_session)
    pending = models.Evaluation(
        employee_id=employees[0].id,
        evaluation_date=date(2026, 12, 17),
        overall_score=0,
        overall_percentage=0,
        overall_comment="",
        created_by="hr@wps.com",
        status="Pending Supervisor",
        supervisor_id=supervisor.id,
    )
    db_session.add(pending)
    db_session.commit()
    headers = login(client, "supervisor@wps.com")
    response = client.post("/api/assistant/chat", headers=headers, json={"message": "Who is pending my review?"})
    assert response.status_code == 200
    assert "1 employee" in response.json()["answer"]


def test_hr_below_threshold(client, db_session):
    setup_assistant(db_session)
    headers = login(client, "hr@wps.com")
    response = client.post("/api/assistant/chat", headers=headers, json={"message": "Who is not eligible for bonus?"})
    assert "Mabafokeng Motaung" in response.json()["answer"]
    assert "Mathabiso Rapholo" not in response.json()["answer"]


def test_rating_scale_and_unknown(client, db_session):
    setup_assistant(db_session)
    hr_headers = login(client, "hr@wps.com")
    scale = client.post("/api/assistant/chat", headers=hr_headers, json={"message": "What is the rating scale?"})
    assert scale.json()["intent"] == "policy_rating_scale"
    assert "1" in scale.json()["answer"] and "5" in scale.json()["answer"] and "Excellent" in scale.json()["answer"]
    unknown = client.post("/api/assistant/chat", headers=hr_headers, json={"message": "Tell me about the moon"})
    assert unknown.json()["intent"] == "unknown"
    assert unknown.json()["suggestions"]


def test_admin_sync_status_and_suggestions(client, db_session):
    setup_assistant(db_session)
    db_session.add(models.Settings(id=1, firm_name="WPS", deployment_mode="cloud", server_url="http://127.0.0.1:8000"))
    db_session.add(models.SyncLog(direction="push", records_pushed=179, records_pulled=0, conflicts=0, status="ok"))
    db_session.commit()
    headers = login(client, "admin@wps.com")
    response = client.post("/api/assistant/chat", headers=headers, json={"message": "Is cloud sync configured?"})
    assert "cloud" in response.json()["answer"].lower()
    assert "127.0.0.1" in response.json()["answer"]
    suggestions = client.get("/api/assistant/suggestions", headers=headers)
    assert suggestions.status_code == 200
    assert suggestions.json()["prompts"]
