from seed import seed_demo_data
from app import models


def test_seed_script_populates_eleven_client_records(db_session):
    seed_demo_data(db_session)
    seed_demo_data(db_session)

    assert db_session.query(models.Employee).count() == 11
    assert db_session.query(models.Evaluation).count() == 11
    assert db_session.query(models.DimensionScore).count() == 110

    for evaluation in db_session.query(models.Evaluation).all():
        dimensions = evaluation.dimensions
        assert len(dimensions) == 10
        assert dimensions[5].dimension_name == "Learning, Growth, Application & Feedback"
        assert dimensions[9].dimension_name == "Innovation & Resourcefulness"