def test_login_success(client):
    response = client.post("/api/auth/login", json={"email": "admin@wps.local", "password": "password"})
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "admin@wps.local"

def test_login_failure(client):
    response = client.post("/api/auth/login", json={"email": "admin@wps.local", "password": "wrong"})
    assert response.status_code == 401