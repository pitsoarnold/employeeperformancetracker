from app.crud import calculate_overall

def test_calculate_overall():
    dims = [
        {"dimension_name": "Test1", "score": 5, "weight": 1.0},
        {"dimension_name": "Test2", "score": 3, "weight": 1.0},
    ]
    overall, percentage = calculate_overall(dims)
    assert overall == 4.0
    assert percentage == 80.0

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