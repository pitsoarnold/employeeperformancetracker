from seed import seed_demo_data
from app import models


def test_seed_script_populates_eleven_client_records(db_session):
    seed_demo_data(db_session)
    seed_demo_data(db_session)

    assert db_session.query(models.Employee).count() == 11
    assert db_session.query(models.Evaluation).count() == 11
    assert db_session.query(models.DimensionScore).count() == 99  # 11 x 9s