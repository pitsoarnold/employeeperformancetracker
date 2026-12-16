from app.incentives import calculate_bonus


def test_incentive_formula_boundaries():
    assert calculate_bonus(59.99)["bonus_percentage"] == 0.0
    assert calculate_bonus(60)["bonus_percentage"] == 20.0
    assert calculate_bonus(80)["bonus_percentage"] == 35.0
    assert calculate_bonus(100)["bonus_percentage"] == 50.0
    assert calculate_bonus(120)["bonus_percentage"] == 50.0
    assert calculate_bonus(88)["bonus_percentage"] == 41.0
    assert calculate_bonus(50)["bonus_percentage"] == 0.0
