from app.raci import RACI_MATRIX, get_raci_for_stage, user_can_act, user_can_view


def test_raci_matrix_has_all_stages():
    assert set(RACI_MATRIX) == {
        "workplan", "report", "self_eval",
        "supervisor_eval", "hr_finalize", "incentive",
    }


def test_raci_stage_codes():
    assert {row["role"]: row["code"] for row in get_raci_for_stage("workplan")} == {
        "employee": "R", "supervisor": "A", "hr": "C", "admin": "I",
    }
    assert {row["role"]: row["code"] for row in get_raci_for_stage("incentive")}["employee"] is None


def test_raci_act_and_view_rules():
    roles = ["employee", "supervisor", "hr", "admin"]
    for stage, matrix in RACI_MATRIX.items():
        for role in roles:
            code = matrix.get(role)
            assert user_can_act(stage, role) == (code in {"R", "A"})
            assert user_can_view(stage, role) == (code is not None)
