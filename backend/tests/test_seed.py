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
    assert "tebello.moeketsi@wps.com" in seed_employee_emails
    assert "mabafokeng.motaung@wps.com" in seed_employee_emails
    assert "makhakhe.keizer@wps.com" not in seed_employee_emails
    assert "mabafokeng@wps.com" not in seed_employee_emails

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
    rapholo_employee = db_session.query(models.Employee).filter(models.Employee.email == "mathabiso.rapholo@wps.com").first()
    assert rapholo_employee.base_salary == 18000
    assert rapholo_employee.pension_rate == 0.05
    payroll_run = db_session.query(models.PayrollRun).first()
    assert payroll_run is not None
    assert db_session.query(models.PayrollItem).filter(
        models.PayrollItem.payroll_run_id == payroll_run.id
    ).count() == 11

    for evaluation in db_session.query(models.Evaluation).all():
        assert evaluation.status == "Completed"
        assert len(evaluation.employee_self_rating) == 10
        assert len(evaluation.supervisor_rating) == 10
        assert len(evaluation.hr_final_rating) == 10
        assert db_session.query(models.Feedback).filter(models.Feedback.evaluation_id == evaluation.id).count() == 3
        dimensions = evaluation.dimensions
        assert len(dimensions) == 10
        assert dimensions[5].dimension_name == "Learning, Growth, Application and Feedback"
        assert dimensions[9].dimension_name == "Creativity and Innovation"

    rapholo = db_session.query(models.Employee).filter(models.Employee.email == "mathabiso.rapholo@wps.com").first()
    motaung = db_session.query(models.Employee).filter(models.Employee.email == "mabafokeng.motaung@wps.com").first()
    rapholo_eval = db_session.query(models.Evaluation).filter(models.Evaluation.employee_id == rapholo.id).first()
    motaung_eval = db_session.query(models.Evaluation).filter(models.Evaluation.employee_id == motaung.id).first()
    assert round(rapholo_eval.overall_percentage, 1) == 88.0
    assert round(motaung_eval.overall_percentage, 1) == 50.0