def test_create_employee(client, auth_headers):
    employee_data = {
        "name": "John Doe",
        "email": "john@example.com",
        "department": "Engineering",
        "job_title": "Software Engineer"
    }
    response = client.post("/api/employees/", json=employee_data, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "john@example.com"
    assert data["is_active"] == True
    assert "id" in data

def test_list_employees(client, auth_headers):
    response = client.get("/api/employees/", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_get_employee(client, auth_headers):
    # Create an employee first
    employee_data = {
        "name": "Jane Smith",
        "email": "jane@example.com",
        "department": "HR",
        "job_title": "HR Manager"
    }
    create_resp = client.post("/api/employees/", json=employee_data, headers=auth_headers)
    emp_id = create_resp.json()["id"]

    response = client.get(f"/api/employees/{emp_id}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["name"] == "Jane Smith"

def test_update_employee(client, auth_headers):
    # Create
    employee_data = {
        "name": "Bob",
        "email": "bob@example.com",
        "department": "Sales",
        "job_title": "Sales Rep"
    }
    create_resp = client.post("/api/employees/", json=employee_data, headers=auth_headers)
    emp_id = create_resp.json()["id"]

    update_data = {"job_title": "Senior Sales Rep"}
    response = client.put(f"/api/employees/{emp_id}", json=update_data, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["job_title"] == "Senior Sales Rep"

def test_soft_delete_employee(client, auth_headers):
    # Create
    employee_data = {
        "name": "Alice",
        "email": "alice@example.com",
        "department": "Marketing",
        "job_title": "Marketing Specialist"
    }
    create_resp = client.post("/api/employees/", json=employee_data, headers=auth_headers)
    emp_id = create_resp.json()["id"]

    response = client.delete(f"/api/employees/{emp_id}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["is_active"] == False

    # Should not appear in list
    list_resp = client.get("/api/employees/", headers=auth_headers)
    assert all(emp["id"] != emp_id for emp in list_resp.json())