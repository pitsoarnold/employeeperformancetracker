from seed import seed_demo_data
from app import models
from app.security import verify_password


def test_seed_script_populates_eleven_client_records(db_session):
    seed_demo_data(db_session)
    seed_demo_data(db_session)

    assert db_session.query(models.Employee).count() == 11
    assert db_session.query(models.Evaluation).count() == 11
    assert db_session.query(models.DimensionScore).count() == 110

    seed_employee_emails = {
        employee.email for employee in db_session.query(models.Employee).all()
    }
    assert "mathabiso.rapholo@wps.com" in seed_employee_emails
    assert "tlhao.ntsoane@wps.com" in seed_employee_emails

    employees = db_session.query(models.Employee).all()
    employee_users = db_session.query(models.AdminUser).filter(models.AdminUser.role == "employee").all()
    assert len(employee_users) == 11
    assert {user.email for user in employee_users} == {employee.email for employee in employees}
    for account in employee_users:
        assert account.is_approved is True
        assert account.is_active is True
        assert account.email == next(employee.email for employee in employees if employee.email == account.email)

    for email, role in [
        ("admin@wps.com", "admin"),
        ("hr@wps.com", "hr"),
        ("supervisor@wps.com", "supervisor"),
    ]:
        user = db_session.query(models.AdminUser).filter(models.AdminUser.email == email).first()
        assert user is not None
        assert user.role == role
        assert user.is_approved is True
        assert user.is_active is True
        assert verify_password("password", user.hashed_password)

    mathabiso = db_session.query(models.AdminUser).filter(models.AdminUser.email == "mathabiso.rapholo@wps.com").first()
    assert mathabiso is not None
    assert verify_password("password", mathabiso.hashed_password)
    assert db_session.query(models.Workplan).count() >= 2

    for evaluation in db_session.query(models.Evaluation).all():
        dimensions = evaluation.dimensions
        assert len(dimensions) == 10
        assert dimensions[5].dimension_name == "Learning, Growth, Application & Feedback"
        assert dimensions[9].dimension_name == "Innovation & Resourcefulness"