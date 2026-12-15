"""
Integration tests for the 360-degree evaluation workflow.
Covers every backend fix from the manual-edit session.
Run: pytest backend/tests/test_360_workflow.py -v
"""

import pytest
from datetime import date
from fastapi.testclient import TestClient

from app.main import app
from app import models, schemas
from app.database import get_db, SessionLocal, Base, engine
from app.security import get_password_hash


# --- Ensure tables exist for the test DB ---
Base.metadata.create_all(bind=engine)


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def _make_user(db, email, role):
    user = db.query(models.AdminUser).filter_by(email=email).first()
    if user:
        user.is_approved = True
        user.is_active = True
        user.role = role
        user.hashed_password = get_password_hash("password123")
        db.commit()
        db.refresh(user)
        return user
    user = models.AdminUser(
        email=email,
        hashed_password=get_password_hash("password123"),
        full_name=f"{role.title()} Test",
        role=role,
        is_approved=True,
        is_active=True,
    )
    db.add(user); db.commit(); db.refresh(user)
    return user


@pytest.fixture
def hr_user(db):
    return _make_user(db, "t360-hr@wps.com", "hr")


@pytest.fixture
def sup_user(db):
    return _make_user(db, "t360-sup@wps.com", "supervisor")


@pytest.fixture
def emp_user(db):
    return _make_user(db, "t360-emp@wps.com", "employee")


@pytest.fixture
def emp_record(db, emp_user):
    emp = db.query(models.Employee).filter_by(email=emp_user.email).first()
    if emp:
        return emp
    emp = models.Employee(
        name="360 Test Employee",
        email=emp_user.email,
        department="Testing",
        job_title="Test Subject",
    )
    db.add(emp); db.commit(); db.refresh(emp)
    return emp


def _login(client, email):
    r = client.post("/api/auth/login", json={"email": email, "password": "password123"})
    assert r.status_code == 200, f"Login failed for {email}: {r.text}"
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


# ---------- TEST 1: schema default ----------
def test_01_evaluation_status_default_is_draft():
    """FIX: schemas.py — EvaluationOut.status default must be 'Draft'."""
    e = schemas.EvaluationOut(
        id=1, employee_id=1, evaluation_date=date.today(),
        overall_score=0.0, overall_percentage=0.0, overall_comment=None,
        created_by="x", created_at="2026-01-01T00:00:00", dimensions=[],
    )
    assert e.status == "Draft", f"Expected Draft, got {e.status}"


# ---------- TEST 2: HR can create ----------
def test_02_hr_can_create_evaluation(client, db, hr_user, emp_record, sup_user):
    """FIX: evaluations.py — HR role allowed in create_evaluation."""
    hdr = _login(client, hr_user.email)
    payload = {
        "employee_id": emp_record.id,
        "evaluation_date": date.today().isoformat(),
        "dimensions": [{"dimension_name": "Quality", "score": 4, "weight": 1.0}],
        "supervisor_id": sup_user.id,
    }
    r = client.post("/api/evaluations", headers=hdr, json=payload)
    assert r.status_code == 201, f"HR create failed: {r.status_code} {r.text}"
    body = r.json()
    assert body["status"] == "Draft"
    assert body["supervisor_id"] == sup_user.id


# ---------- TEST 3: full 3-stage transition ----------
def test_03_full_workflow_transitions(client, db, hr_user, emp_user, emp_record, sup_user):
    """FIX: submit-self / submit-supervisor / finalize move status correctly."""
    # HR creates
    hr_hdr = _login(client, hr_user.email)
    payload = {
        "employee_id": emp_record.id,
        "evaluation_date": date.today().isoformat(),
        "dimensions": [{"dimension_name": "Quality", "score": 4, "weight": 1.0}],
        "supervisor_id": sup_user.id,
    }
    created = client.post("/api/evaluations", headers=hr_hdr, json=payload)
    assert created.status_code == 201
    eval_id = created.json()["id"]

    # Employee submits self
    emp_hdr = _login(client, emp_user.email)
    r = client.post(
        f"/api/evaluations/{eval_id}/submit-self",
        headers=emp_hdr,
        json={"dimensions": [{"dimension_name": "Quality", "score": 5, "weight": 1.0}],
              "overall_comment": "self"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "Pending Supervisor"

    # Supervisor submits
    sup_hdr = _login(client, sup_user.email)
    r = client.post(
        f"/api/evaluations/{eval_id}/submit-supervisor",
        headers=sup_hdr,
        json={"dimensions": [{"dimension_name": "Quality", "score": 4, "weight": 1.0}],
              "overall_comment": "sup"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "Pending HR"

    # HR finalizes
    r = client.post(
        f"/api/evaluations/{eval_id}/finalize",
        headers=hr_hdr,
        json={"dimensions": [{"dimension_name": "Quality", "score": 4, "weight": 1.0}],
              "overall_comment": "hr final"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "Completed"
    assert body["overall_percentage"] == 80.0  # 4 × 20


# ---------- TEST 4: status guards ----------
def test_04_stage_guards_reject_out_of_order(client, db, hr_user, emp_user, emp_record, sup_user):
    """A stage cannot fire unless the previous one completed."""
    hr_hdr = _login(client, hr_user.email)
    payload = {
        "employee_id": emp_record.id,
        "evaluation_date": date.today().isoformat(),
        "dimensions": [{"dimension_name": "Q", "score": 4, "weight": 1.0}],
        "supervisor_id": sup_user.id,
    }
    eval_id = client.post("/api/evaluations", headers=hr_hdr, json=payload).json()["id"]

    # Supervisor tries before employee submits → 409
    sup_hdr = _login(client, sup_user.email)
    r = client.post(f"/api/evaluations/{eval_id}/submit-supervisor",
                    headers=sup_hdr,
                    json={"dimensions": [{"dimension_name": "Q", "score": 4, "weight": 1.0}]})
    assert r.status_code == 409, f"Expected 409, got {r.status_code}"

    # HR tries before supervisor submits → 409
    r = client.post(f"/api/evaluations/{eval_id}/finalize",
                    headers=hr_hdr,
                    json={"dimensions": [{"dimension_name": "Q", "score": 4, "weight": 1.0}]})
    assert r.status_code == 409, f"Expected 409, got {r.status_code}"


# ---------- TEST 5: feedback upsert ----------
def test_05_feedback_upserts(client, db, hr_user, emp_user, emp_record, sup_user):
    """Submitting the same stage twice updates the row, does not duplicate."""
    hr_hdr = _login(client, hr_user.email)
    payload = {
        "employee_id": emp_record.id,
        "evaluation_date": date.today().isoformat(),
        "dimensions": [{"dimension_name": "Q", "score": 4, "weight": 1.0}],
        "supervisor_id": sup_user.id,
    }
    eval_id = client.post("/api/evaluations", headers=hr_hdr, json=payload).json()["id"]

    emp_hdr = _login(client, emp_user.email)
    # submit twice — but the second will hit 409 because status changed.
    # So test the upsert directly via the /feedback endpoint (which does not transition).
    r1 = client.post(f"/api/evaluations/{eval_id}/feedback",
                     headers=emp_hdr,
                     json={"relationship": "Self",
                           "ratings": [{"dimension_name": "Q", "score": 3, "weight": 1.0}],
                           "comment": "first"})
    assert r1.status_code == 201, r1.text

    r2 = client.post(f"/api/evaluations/{eval_id}/feedback",
                     headers=emp_hdr,
                     json={"relationship": "Self",
                           "ratings": [{"dimension_name": "Q", "score": 5, "weight": 1.0}],
                           "comment": "second"})
    assert r2.status_code == 201, r2.text

    # Both calls should reference the same feedback row (upsert)
    all_feedback = client.get(f"/api/evaluations/{eval_id}/feedback", headers=emp_hdr).json()
    self_rows = [f for f in all_feedback if f["relationship"] == "Self"]
    assert len(self_rows) == 1, f"Expected 1 upserted row, got {len(self_rows)}"
    assert self_rows[0]["comment"] == "second"


# ---------- TEST 6: employee workflow scoping ----------
def test_06_employee_workflow_excludes_completed(client, db, hr_user, emp_user, emp_record, sup_user):
    """FIX: employee workflow list must only show Draft evaluations."""
    hr_hdr = _login(client, hr_user.email)
    emp_hdr = _login(client, emp_user.email)
    sup_hdr = _login(client, sup_user.email)

    # Create and complete one evaluation
    payload = {
        "employee_id": emp_record.id,
        "evaluation_date": date.today().isoformat(),
        "dimensions": [{"dimension_name": "Q", "score": 4, "weight": 1.0}],
        "supervisor_id": sup_user.id,
    }
    eval_id = client.post("/api/evaluations", headers=hr_hdr, json=payload).json()["id"]
    client.post(f"/api/evaluations/{eval_id}/submit-self", headers=emp_hdr,
                json={"dimensions": [{"dimension_name": "Q", "score": 4, "weight": 1.0}]})
    client.post(f"/api/evaluations/{eval_id}/submit-supervisor", headers=sup_hdr,
                json={"dimensions": [{"dimension_name": "Q", "score": 4, "weight": 1.0}]})
    client.post(f"/api/evaluations/{eval_id}/finalize", headers=hr_hdr,
                json={"dimensions": [{"dimension_name": "Q", "score": 4, "weight": 1.0}]})

    # Employee's pending workflow must NOT include the completed one
    pending = client.get("/api/evaluations/workflow/pending", headers=emp_hdr).json()
    ids = [item["id"] for item in pending]
    assert eval_id not in ids, f"Completed evaluation {eval_id} leaked into employee pending list"


# ---------- TEST 7: cross-employee access denied ----------
def test_07_employee_cannot_read_other_employee(client, db, hr_user, emp_record, sup_user):
    """Access control: employee role scoped to own email."""
    other = db.query(models.AdminUser).filter_by(email="t360-other@wps.com").first()
    if other is None:
        other = models.AdminUser(
            email="t360-other@wps.com",
            hashed_password=get_password_hash("password123"),
            full_name="Other",
            role="employee",
            is_approved=True, is_active=True,
        )
        db.add(other); db.commit()

    hdr = _login(client, other.email)
    r = client.get(f"/api/employees/{emp_record.id}/evaluations", headers=hdr)
    assert r.status_code == 403, f"Expected 403, got {r.status_code}"


# ---------- TEST 8: aggregate restricted to HR/admin ----------
def test_08_aggregate_feedback_role_gated(client, db, emp_user):
    """Aggregate endpoint must reject non-HR/non-admin roles."""
    hdr = _login(client, emp_user.email)
    r = client.get("/api/feedback/aggregate", headers=hdr)
    assert r.status_code == 403, f"Expected 403, got {r.status_code}"