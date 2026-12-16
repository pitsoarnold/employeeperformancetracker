import re

from sqlalchemy.orm import Session

from app import models
from app.incentives import calculate_bonus
from app.payroll import calculate_paye


def classify_intent(message: str) -> str:
    text = (message or "").lower()
    if re.search(r"\b(payroll summary|summarize payroll|payroll totals)\b", text):
        return "payroll_summary"
    if re.search(r"\b(team average|average team|team score)\b", text):
        return "team_average"
    if re.search(r"\b(rating scale|1 to 5|very poor|excellent)\b", text):
        return "policy_rating_scale"
    if re.search(r"\b(bonus formula|how is bonus|50%|salary bonus)\b", text):
        return "policy_bonus_formula"
    if re.search(r"\b(raci|responsible|accountable)\b", text):
        return "raci_explain"
    if re.search(r"\b(sync|cloud|push|pull|last sync)\b", text):
        return "sync_status"
    if re.search(r"\b(below|threshold|not eligible|under 60)\b", text):
        return "team_below_threshold"
    if re.search(r"\b(pending|awaiting|review)\b", text):
        return "team_pending"
    if re.search(r"\b(payslip|net pay|paye|tax|pension)\b", text):
        return "my_payslip"
    if re.search(r"\b(bonus|incentive)\b", text):
        return "my_bonus"
    if re.search(r"\b(workplan|task|due|kpi|action|challenge)\b", text):
        return "my_workplan"
    if re.search(r"\b(score|evaluation|performance|rating)\b", text):
        return "my_score"
    if re.search(r"\b(help|what can|assist)\b", text):
        return "help"
    return "unknown"


def _lsl(value: float) -> str:
    return f"LSL {value:,.2f}"


def build_context(db: Session, current_user: models.AdminUser) -> dict:
    role = current_user.role
    if role == "employee":
        employee = db.query(models.Employee).filter(
            models.Employee.email == current_user.email,
            models.Employee.is_active.is_(True),
        ).first()
        if not employee:
            return {"role": role, "employee": None}
        evaluation = (
            db.query(models.Evaluation)
            .filter(
                models.Evaluation.employee_id == employee.id,
                models.Evaluation.status == models.EvaluationStatus.COMPLETED.value,
            )
            .order_by(models.Evaluation.evaluation_date.desc())
            .first()
        )
        payroll_item = (
            db.query(models.PayrollItem)
            .join(models.PayrollRun)
            .filter(models.PayrollItem.employee_id == employee.id)
            .order_by(models.PayrollRun.created_at.desc())
            .first()
        )
        workplans = db.query(models.Workplan).filter(models.Workplan.employee_id == employee.id).all()
        pending = db.query(models.Evaluation).filter(
            models.Evaluation.employee_id == employee.id,
            models.Evaluation.status == models.EvaluationStatus.DRAFT.value,
        ).count()
        return {
            "role": role,
            "employee": employee,
            "evaluation": evaluation,
            "bonus": calculate_bonus(evaluation.overall_percentage)["bonus_percentage"] if evaluation else 0.0,
            "payroll_item": payroll_item,
            "workplans": workplans,
            "pending_drafts": pending,
        }

    if role == "supervisor":
        team = db.query(models.Employee).filter(
            models.Employee.supervisor_id == current_user.id,
            models.Employee.is_active.is_(True),
        ).all()
        team_ids = [employee.id for employee in team]
        pending = db.query(models.Evaluation).filter(
            models.Evaluation.employee_id.in_(team_ids),
            models.Evaluation.status == models.EvaluationStatus.PENDING_SUPERVISOR.value,
        ).all() if team_ids else []
        scores = []
        for employee in team:
            evaluation = (
                db.query(models.Evaluation)
                .filter(
                    models.Evaluation.employee_id == employee.id,
                    models.Evaluation.status == models.EvaluationStatus.COMPLETED.value,
                )
                .order_by(models.Evaluation.evaluation_date.desc())
                .first()
            )
            if evaluation:
                scores.append(evaluation.overall_percentage)
        below = [
            {"name": employee.name, "score": next(
                (evaluation.overall_percentage for evaluation in db.query(models.Evaluation).filter(
                    models.Evaluation.employee_id == employee.id,
                    models.Evaluation.status == models.EvaluationStatus.COMPLETED.value,
                ).order_by(models.Evaluation.evaluation_date.desc()).all()[:1]),
                None,
            )}
            for employee in team
        ]
        below = [item for item in below if item["score"] is not None and item["score"] < 60]
        workplans = db.query(models.Workplan).filter(models.Workplan.employee_id.in_(team_ids)).all() if team_ids else []
        return {
            "role": role,
            "team": team,
            "pending": pending,
            "team_average": round(sum(scores) / len(scores), 1) if scores else 0.0,
            "below": below,
            "workplans": workplans,
        }

    if role in {"hr", "admin"}:
        employees = db.query(models.Employee).filter(models.Employee.is_active.is_(True)).all()
        below = []
        all_evaluations = []
        for employee in employees:
            evaluation = (
                db.query(models.Evaluation)
                .filter(
                    models.Evaluation.employee_id == employee.id,
                    models.Evaluation.status == models.EvaluationStatus.COMPLETED.value,
                )
                .order_by(models.Evaluation.evaluation_date.desc())
                .first()
            )
            if evaluation:
                all_evaluations.append(evaluation)
                if evaluation.overall_percentage < 60:
                    below.append({
                        "name": employee.name,
                        "email": employee.email,
                        "score": evaluation.overall_percentage,
                    })
        pending_hr = db.query(models.Evaluation).filter(
            models.Evaluation.status == models.EvaluationStatus.PENDING_HR.value
        ).all()
        latest_run = db.query(models.PayrollRun).order_by(models.PayrollRun.created_at.desc()).first()
        payroll_items = latest_run.items if latest_run else []
        settings = db.query(models.Settings).filter(models.Settings.id == 1).first()
        sync_logs = db.query(models.SyncLog).order_by(models.SyncLog.at.desc()).limit(5).all()
        context = {
            "role": role,
            "employees": employees,
            "below": below,
            "pending_hr": pending_hr,
            "latest_run": latest_run,
            "payroll_items": payroll_items,
            "payroll_totals": {
                "gross": sum(item.gross_pay for item in payroll_items),
                "paye": sum(item.paye_tax for item in payroll_items),
                "pension": sum(item.pension for item in payroll_items),
                "net": sum(item.net_pay for item in payroll_items),
            },
        }
        if role == "admin":
            context.update({
                "settings": settings,
                "sync_logs": sync_logs,
                "pending_accounts": db.query(models.AdminUser).filter(models.AdminUser.is_approved.is_(False)).count(),
            })
        return context

    return {"role": role}


def role_suggestions(current_user: models.AdminUser, db: Session) -> dict:
    context = build_context(db, current_user)
    role = current_user.role
    if role == "employee":
        prompts = ["What is my bonus?", "Show my latest payslip", "What is my workplan?", "How is my performance?"]
        proactive = []
        if context.get("pending_drafts"):
            proactive.append(f"Your self-evaluation is pending ({context['pending_drafts']} draft).")
    elif role == "supervisor":
        count = len(context.get("pending", []))
        prompts = ["Who is pending my review?", "What is my team average?", "Which team members are below threshold?", "Summarize my team's workplans"]
        proactive = [f"You have {count} evaluation(s) awaiting your review."] if count else []
    elif role == "hr":
        count = len(context.get("below", []))
        prompts = ["Who is not eligible for bonus?", "Summarize payroll", "Explain PAYE", "What is the rating scale?"]
        proactive = [f"{count} employee(s) are below the 60% bonus threshold."]
    else:
        settings = context.get("settings")
        log_count = len(context.get("sync_logs", []))
        prompts = ["Is cloud sync configured?", "Summarize payroll", "Who is pending HR?", "Show admin help"]
        proactive = [f"Cloud sync log contains {log_count} recent entry/entries."]
    return {"prompts": prompts, "proactive": proactive}


def answer(db: Session, current_user: models.AdminUser, message: str, history: list | None = None) -> dict:
    text = (message or "").strip()
    intent = classify_intent(text)
    lower = text.lower()

    if current_user.role == "employee":
        own = db.query(models.Employee).filter(models.Employee.email == current_user.email).first()
        own_tokens = {
            (own.name.lower() if own else ""),
            (own.email.lower() if own else ""),
        } - {""}
        for employee in db.query(models.Employee).all():
            if employee.email.lower() == (own.email.lower() if own else ""):
                continue
            name_tokens = employee.name.lower().split()
            if (
                employee.email.lower() in lower
                or employee.name.lower() in lower
                or any(token.rstrip("'.") in lower for token in name_tokens if len(token) > 2)
            ):
                return {
                    "intent": "forbidden",
                    "answer": "I can only show your own performance and payroll information.",
                    "suggestions": ["What is my bonus?", "Show my latest payslip", "What is my workplan?"],
                    "data_points": {},
                }

    context = build_context(db, current_user)
    role = current_user.role
    suggestions = role_suggestions(current_user, db)["prompts"][:4]

    if intent == "my_bonus":
        evaluation = context.get("evaluation")
        if not evaluation:
            reply = "No completed evaluation is available yet, so no bonus is calculated."
        else:
            bonus = calculate_bonus(evaluation.overall_percentage)
            employee = context["employee"]
            item = context.get("payroll_item")
            bonus_amount = item.bonus_amount if item else employee.base_salary * (bonus["bonus_percentage"] / 100)
            reply = (
                f"Based on your completed evaluation from {evaluation.evaluation_date.isoformat()}, "
                f"your score is {evaluation.overall_percentage:.1f}% and your bonus is "
                f"{bonus['bonus_percentage']:.1f}% — { _lsl(bonus_amount) } "
                f"({'eligible' if bonus['eligible'] else 'not eligible'})."
            )
        return {"intent": intent, "answer": reply, "suggestions": suggestions, "data_points": {"bonus_percentage": context.get("bonus")}}

    if intent in {"my_payslip", "payroll_paye_explain"}:
        item = context.get("payroll_item")
        if role == "employee" and item:
            reply = (
                f"Your latest payslip has gross pay {_lsl(item.gross_pay)}, PAYE {_lsl(item.paye_tax)}, "
                f"pension {_lsl(item.pension)}, and net pay {_lsl(item.net_pay)}."
            )
        elif role in {"hr", "admin"}:
            totals = context.get("payroll_totals", {})
            reply = (
                f"The latest payroll totals are gross {_lsl(totals.get('gross', 0))}, "
                f"PAYE {_lsl(totals.get('paye', 0))}, pension {_lsl(totals.get('pension', 0))}, "
                f"and net {_lsl(totals.get('net', 0))}."
            )
        else:
            reply = "PAYSIP data is available for employees and payroll totals are available to HR/Admin."
        return {"intent": intent, "answer": reply, "suggestions": suggestions, "data_points": {}}

    if intent == "my_score":
        evaluation = context.get("evaluation")
        if evaluation:
            reply = (
                f"Based on your completed evaluation from {evaluation.evaluation_date.isoformat()}, "
                f"your overall score is {evaluation.overall_percentage:.1f}%."
            )
        else:
            reply = "No completed evaluation is available for your account yet."
        return {"intent": intent, "answer": reply, "suggestions": suggestions, "data_points": {"score": evaluation.overall_percentage if evaluation else None}}

    if intent == "my_workplan":
        workplans = context.get("workplans", [])
        if not workplans:
            reply = "No workplan is assigned to your account."
        else:
            task_count = sum(len(workplan.tasks or []) for workplan in workplans)
            reply = f"You have {len(workplans)} workplan(s) containing {task_count} task(s)."
        return {"intent": intent, "answer": reply, "suggestions": suggestions, "data_points": {"workplan_count": len(workplans)}}

    if intent == "team_pending":
        if role == "supervisor":
            pending = context.get("pending", [])
            reply = f"{len(pending)} employee evaluation(s) are awaiting your supervisor review."
        elif role in {"hr", "admin"}:
            reply = f"{len(context.get('pending_hr', []))} evaluation(s) are awaiting HR finalization."
        else:
            reply = f"{context.get('pending_drafts', 0)} self-evaluation draft(s) are pending."
        return {"intent": intent, "answer": reply, "suggestions": suggestions, "data_points": {"pending": len(context.get("pending", context.get("pending_hr", [])))}}

    if intent == "team_average":
        reply = f"Your team average completed-evaluation score is {context.get('team_average', 0):.1f}%."
        return {"intent": intent, "answer": reply, "suggestions": suggestions, "data_points": {"team_average": context.get("team_average", 0)}}

    if intent == "team_below_threshold":
        below = context.get("below", [])
        if below:
            names = ", ".join(f"{item['name']} ({item['score']:.1f}% — not eligible)" for item in below)
            reply = f"Below the 60% bonus threshold: {names}."
        else:
            reply = "No employees are below the 60% bonus threshold."
        return {"intent": intent, "answer": reply, "suggestions": suggestions, "data_points": {"below_count": len(below)}}

    if intent == "payroll_summary":
        totals = context.get("payroll_totals", {})
        reply = f"The latest payroll is gross {_lsl(totals.get('gross', 0))}, PAYE {_lsl(totals.get('paye', 0))}, pension {_lsl(totals.get('pension', 0))}, net {_lsl(totals.get('net', 0))}."
        return {"intent": intent, "answer": reply, "suggestions": suggestions, "data_points": totals}

    if intent == "policy_rating_scale":
        reply = "The WPS rating scale is 1–5: 1 Very Poor, 2 Poor, 3 Average, 4 Good, 5 Excellent."
        return {"intent": intent, "answer": reply, "suggestions": suggestions, "data_points": {"scale": "1-5"}}

    if intent == "policy_bonus_formula":
        reply = "Bonus formula: below 60% = 0%; 60% = 20%; 80% = 35%; 100% = 50%; 50% is the maximum."
        return {"intent": intent, "answer": reply, "suggestions": suggestions, "data_points": {"threshold": 60, "max_bonus": 50}}

    if intent == "raci_explain":
        reply = "RACI: R performs the work, A owns and approves it, C is consulted, and I is informed."
        return {"intent": intent, "answer": reply, "suggestions": suggestions, "data_points": {}}

    if intent == "sync_status":
        settings = context.get("settings")
        logs = context.get("sync_logs", [])
        if settings:
            last = settings.last_sync_at.isoformat() if settings.last_sync_at else "never"
            reply = f"Cloud sync is configured in {settings.deployment_mode} mode with server URL {settings.server_url or 'not set'}; last sync: {last}. Recent SyncLog entries: {len(logs)}."
        else:
            reply = "Cloud sync settings are available to administrators."
        return {"intent": intent, "answer": reply, "suggestions": suggestions, "data_points": {"sync_logs": len(logs)}}

    if intent == "help" or intent == "unknown":
        reply = "I can help with performance scores, bonuses, payslips, workplans, pending reviews, RACI, payroll, or cloud sync. Ask a specific WPS question."
        return {"intent": "unknown" if intent == "unknown" else intent, "answer": reply, "suggestions": suggestions, "data_points": {}}

    reply = "I can help with performance, payroll, workplans, reviews, RACI, or cloud sync."
    return {"intent": intent, "answer": reply, "suggestions": suggestions, "data_points": {}}
