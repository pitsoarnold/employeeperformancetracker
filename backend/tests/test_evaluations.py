from app.crud import create_admin_user
from app.crud import calculate_overall

def test_calculate_overall():
    dims = [
        {"dimension_name": "Test1", "score": 5, "weight": 1.0},
        {"dimension_name": "Test2", "score": 3, "weight": 1.0},
    ]
    overall, percentage = calculate_overall(dims)
    assert overall == 4.0
    assert percentage == 80.0

def test_create_evaluation_accepts_half_point_score(client, auth_headers):
    employee = client.post(
        "/api/employees",
        headers=auth_headers,
        json={
            "name": "Half Point",
            "email": "half.point@example.com",
            "department": "IT",
            "job_title": "Analyst",
        },
    ).json()
    response = client.post(
        "/api/evaluations",
        headers=auth_headers,
        json={
            "employee_id": employee["id"],
            "evaluation_date": "2026-12-16",
            "dimensions": [
                {"dimension_name": "Outcomes & Impact", "score": 4.5},
                {"dimension_name": "Communication & Responsiveness", "score": 3.5},
            ],
        },
    )
    assert response.status_code == 201
    assert response.json()["overall_percentage"] == 80.0

def test_create_evaluation(client, auth_headers):
    # Create employee
    employee_data = {
        "name": "Eva",
        "email": "eva@example.com",
        "department": "IT",
        "job_title": "Developer"
    }
    emp_resp = client.post("/api/employees/", json=employee_data, headers=auth_headers)
    emp_id = emp_resp.json()["id"]

    dimensions = [
        {"dimension_name": "Outcomes and Impact", "score": 5, "comment": "Excellent"},
        {"dimension_name": "Communication and responsiveness", "score": 4, "comment": "Good"},
    ]
    eval_data = {
        "employee_id": emp_id,
        "evaluation_date": "2025-04-01",
        "overall_comment": "Great performance",
        "dimensions": dimensions
    }
    response = client.post("/api/evaluations", json=eval_data, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["overall_score"] == 4.5
    assert data["overall_percentage"] == 90.0
    assert len(data["dimensions"]) == 2

def test_list_employee_evaluations(client, auth_headers):
    # Create employee and evaluation
    employee_data = {
        "name": "Mike",
        "email": "mike@example.com",
        "department": "Ops",
        "job_title": "Ops Manager"
    }
    emp_resp = client.post("/api/employees/", json=employee_data, headers=auth_headers)
    emp_id = emp_resp.json()["id"]

    dimensions = [
        {"dimension_name": "Outcomes and Impact", "score": 4},
    ]
    eval_data = {
        "employee_id": emp_id,
        "evaluation_date": "2025-04-02",
        "dimensions": dimensions
    }
    client.post("/api/evaluations", json=eval_data, headers=auth_headers)

    response = client.get(f"/api/employees/{emp_id}/evaluations", headers=auth_headers)
    assert response.status_code == 200
    assert len(response.json()) == 1

def test_get_single_evaluation(client, auth_headers):
    # Setup similar to above, then get evaluation id
    employee_data = {
        "name": "Sara",
        "email": "sara@example.com",
        "department": "Finance",
        "job_title": "Accountant"
    }
    emp_resp = client.post("/api/employees/", json=employee_data, headers=auth_headers)
    emp_id = emp_resp.json()["id"]

    dimensions = [
        {"dimension_name": "Problem Solving skills", "score": 5, "comment": "Very good"},
    ]
    eval_data = {
        "employee_id": emp_id,
        "evaluation_date": "2025-04-03",
        "dimensions": dimensions
    }
    eval_resp = client.post("/api/evaluations", json=eval_data, headers=auth_headers)
    eval_id = eval_resp.json()["id"]

    response = client.get(f"/api/evaluations/{eval_id}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["id"] == eval_id


def test_three_stage_evaluation_workflow_and_feedback_access(client, db_session, auth_headers):
    employee_response = client.post(
        "/api/employees/",
        json={"name": "Workflow User", "email": "workflow@example.com", "department": "IT", "job_title": "Analyst"},
        headers=auth_headers,
    )
    employee_id = employee_response.json()["id"]
    supervisor = create_admin_user(
        db_session, email="supervisor@example.com", password="password",
        full_name="Supervisor", role="supervisor",
    )
    employee_user = create_admin_user(
        db_session, email="workflow@example.com", password="password",
        full_name="Workflow User", role="employee",
    )
    dimensions = [{"dimension_name": "Outcomes and Impact", "score": 4}]
    response = client.post(
        "/api/evaluations",
        json={"employee_id": employee_id, "evaluation_date": "2025-05-01",
              "supervisor_id": supervisor.id, "dimensions": dimensions},
        headers=auth_headers,
    )
    assert response.status_code == 201
    evaluation_id = response.json()["id"]
    assert response.json()["status"] == "Draft"

    def login(email):
        response = client.post("/api/auth/login", json={"email": email, "password": "password"})
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    self_headers = login("workflow@example.com")
    supervisor_headers = login("supervisor@example.com")

    assert client.post(
        f"/api/evaluations/{evaluation_id}/submit-self",
        json={"dimensions": dimensions}, headers=supervisor_headers,
    ).status_code == 403
    self_submission = client.post(
        f"/api/evaluations/{evaluation_id}/submit-self",
        json={"dimensions": dimensions}, headers=self_headers,
    )
    assert self_submission.status_code == 200
    assert self_submission.json()["status"] == "Pending Supervisor"

    pending = client.get("/api/evaluations/workflow/pending", headers=supervisor_headers)
    assert [item["id"] for item in pending.json()] == [evaluation_id]
    supervisor_submission = client.post(
        f"/api/evaluations/{evaluation_id}/submit-supervisor",
        json={"dimensions": [{"dimension_name": "Outcomes and Impact", "score": 3}]},
        headers=supervisor_headers,
    )
    assert supervisor_submission.status_code == 200
    assert supervisor_submission.json()["status"] == "Pending HR"

    finalized = client.post(
        f"/api/evaluations/{evaluation_id}/finalize",
        json={"dimensions": [{"dimension_name": "Outcomes and Impact", "score": 5}]},
        headers=auth_headers,
    )
    assert finalized.status_code == 200
    assert finalized.json()["status"] == "Completed"
    assert finalized.json()["overall_percentage"] == 100
    assert [item["relationship"] for item in client.get(
        f"/api/evaluations/{evaluation_id}/feedback", headers=auth_headers,
    ).json()] == ["Self", "Supervisor", "HR"]
    assert client.get("/api/feedback/aggregate", headers=auth_headers).json() == [
        {"relationship": "Self", "average_score": 80, "response_count": 1},
        {"relationship": "Supervisor", "average_score": 60, "response_count": 1},
        {"relationship": "HR", "average_score": 100, "response_count": 1},
    ]