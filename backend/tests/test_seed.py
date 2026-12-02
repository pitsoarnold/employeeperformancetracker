from seed import seed_demo_data
from app import models


def test_seed_script_populates_five_complete_and_repeatable_records(db_session):
    seed_demo_data(db_session)
    seed_demo_data(db_session)

    assert db_session.query(models.Employee).count() == 5
    assert db_session.query(models.Workplan).count() == 5
    assert db_session.query(models.Report).count() == 5
    assert db_session.query(models.Evaluation).count() == 5
