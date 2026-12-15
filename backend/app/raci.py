RACI_MATRIX: dict[str, dict[str, str | None]] = {
    "workplan": {"employee": "R", "supervisor": "A", "hr": "C", "admin": "I"},
    "report": {"employee": "R", "supervisor": "A", "hr": "C", "admin": "I"},
    "self_eval": {"employee": "R", "supervisor": "C", "hr": "A", "admin": "I"},
    "supervisor_eval": {"supervisor": "R", "hr": "A", "employee": "I", "admin": "I"},
    "hr_finalize": {"hr": "R", "admin": "A", "employee": "I", "supervisor": "I"},
    "incentive": {"hr": "R", "admin": "A", "supervisor": None, "employee": None},
}


RESPONSIBILITIES: dict[str, dict[str, str]] = {
    "workplan": {
        "employee": "Prepare and maintain assigned workplan tasks.",
        "supervisor": "Approve the workplan and team priorities.",
        "hr": "Review workplan alignment with organisational goals.",
        "admin": "Receive workplan reporting information.",
    },
    "report": {
        "employee": "Submit progress and completed task reports.",
        "supervisor": "Approve and assess employee reports.",
        "hr": "Review reported progress for HR oversight.",
        "admin": "Receive report information.",
    },
    "self_eval": {
        "employee": "Complete the employee self-evaluation.",
        "supervisor": "Review the employee's self-evaluation.",
        "hr": "Own and oversee the 360 self-evaluation stage.",
        "admin": "Receive self-evaluation information.",
    },
    "supervisor_eval": {
        "employee": "Remain informed about the supervisor review.",
        "supervisor": "Complete the assigned supervisor evaluation.",
        "hr": "Approve the supervisor evaluation stage.",
        "admin": "Receive supervisor evaluation information.",
    },
    "hr_finalize": {
        "employee": "Remain informed about the final evaluation.",
        "supervisor": "Remain informed about HR finalisation.",
        "hr": "Complete and approve the final evaluation.",
        "admin": "Approve the HR finalisation process.",
    },
    "incentive": {
        "employee": "No sensitive incentive access.",
        "supervisor": "No sensitive incentive access.",
        "hr": "Calculate and recommend the incentive.",
        "admin": "Approve the final incentive decision.",
    },
}


def get_raci_for_stage(stage: str) -> list[dict[str, str | None]]:
    stage_matrix = RACI_MATRIX.get(stage)
    if stage_matrix is None:
        return []
    rows = []
    for role, code in stage_matrix.items():
        rows.append({
            "role": role,
            "code": code,
            "responsibility": RESPONSIBILITIES.get(stage, {}).get(
                role, "No responsibility assigned."
            ),
        })
    return rows


def user_can_act(stage: str, user_role: str) -> bool:
    code = RACI_MATRIX.get(stage, {}).get(user_role)
    return code in {"R", "A"}


def user_can_view(stage: str, user_role: str) -> bool:
    code = RACI_MATRIX.get(stage, {}).get(user_role)
    return code is not None
