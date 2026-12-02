def test_login_success(client):
    response = client.post("/api/auth/login", json={"email": "admin@wps.com", "password": "password"})
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "admin@wps.com"

def test_login_failure(client):
    response = client.post("/api/auth/login", json={"email": "admin@wps.com", "password": "wrong"})
    assert response.status_code == 401


def test_employee_registration_requires_admin_approval(client, auth_headers):
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Jamie Chen",
            "email": "jamie.chen@example.com",
            "password": "secure-password",
            "department": "Finance",
            "job_title": "Financial Analyst",
        },
    )
    assert registration.status_code == 202
    assert client.post(
        "/api/auth/login",
        json={"email": "jamie.chen@example.com", "password": "secure-password"},
    ).status_code == 401

    pending = next(
        account
        for account in client.get("/api/auth/accounts", headers=auth_headers).json()
        if account["email"] == "jamie.chen@example.com"
    )
    approved = client.post(
        f"/api/auth/accounts/{pending['id']}/approve", headers=auth_headers
    )
    assert approved.status_code == 200
    assert approved.json()["is_approved"] is True
    assert client.post(
        "/api/auth/login",
        json={"email": "jamie.chen@example.com", "password": "secure-password"},
    ).status_code == 200


def test_forgot_password_and_admin_reset(client, auth_headers):
    request = client.post(
        "/api/auth/forgot-password",
        json={"email": "admin@wps.com"},
    )
    assert request.status_code == 200
    account = next(
        item
        for item in client.get("/api/auth/accounts", headers=auth_headers).json()
        if item["email"] == "admin@wps.com"
    )
    assert account["password_reset_requested"] is True

    reset = client.post(
        f"/api/auth/accounts/{account['id']}/reset-password",
        headers=auth_headers,
        json={"password": "another-secure-password"},
    )
    assert reset.status_code == 200
    assert reset.json()["password_reset_requested"] is False
    assert client.post(
        "/api/auth/login",
        json={"email": "admin@wps.com", "password": "another-secure-password"},
    ).status_code == 200