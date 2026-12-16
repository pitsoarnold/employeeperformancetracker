from app import models
from app.crud import create_admin_user
from app.sync import push_changes, pull_changes, run_sync


def test_demo_push_and_pull_idempotent(db_session, tmp_path, monkeypatch):
    employee = models.Employee(
        name="Sync Employee",
        email="sync@example.com",
        department="IT",
        job_title="Engineer",
        sync_id="sync-employee-1",
    )
    db_session.add(employee)
    db_session.commit()
    settings = models.Settings(id=1, firm_name="WPS", deployment_mode="cloud", server_url="http://demo")
    db_session.add(settings)
    db_session.commit()

    first = push_changes(db_session, "http://demo")
    second = push_changes(db_session, "http://demo")
    pulled = pull_changes(db_session, "http://demo")
    assert first["pushed"] >= 1
    assert second["pushed"] >= 0
    assert pulled["pulled"] >= 1
    assert db_session.query(models.Employee).filter(models.Employee.sync_id == "sync-employee-1").count() == 1


def test_local_sync_disabled(db_session):
    db_session.add(models.Settings(id=1, firm_name="WPS", deployment_mode="local", server_url=None))
    db_session.commit()
    assert run_sync(db_session)["status"] == "disabled"


def test_sync_rbac(client, db_session):
    employee = create_admin_user(db_session, "sync.employee@wps.com", "password", "Employee", role="employee")
    admin = db_session.query(models.AdminUser).filter(models.AdminUser.email == "admin@wps.com").first()
    db_session.add(models.Settings(id=1, firm_name="WPS", deployment_mode="cloud", server_url="http://demo"))
    db_session.commit()

    def login(email):
        response = client.post("/api/auth/login", json={"email": email, "password": "password"})
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    employee_headers = login("sync.employee@wps.com")
    admin_headers = login("admin@wps.com")
    assert client.post("/api/sync/now", headers=employee_headers).status_code == 403
    assert client.post("/api/sync/now", headers=admin_headers).status_code == 200
