from datetime import datetime
from sqlalchemy.orm import Session

from app import models
from app.incentives import calculate_bonus


PAYE_MODE = "banded"
PAYE_FLAT_RATE = 0.20
TAX_CREDIT_MONTHLY = 970.0
MONTHLY_FIRST_BAND = 5760.0


def calculate_paye(monthly_taxable: float) -> float:
    taxable = max(0.0, float(monthly_taxable))
    if PAYE_MODE == "flat":
        tax = taxable * PAYE_FLAT_RATE
    else:
        if taxable <= 5000.0:
            tax = 0.0
        else:
            first = min(taxable, MONTHLY_FIRST_BAND) * 0.20
            above = max(0.0, taxable - MONTHLY_FIRST_BAND) * 0.30
            tax = first + above
    tax -= TAX_CREDIT_MONTHLY
    return round(max(0.0, tax), 2)


def calculate_payroll_item(db: Session, employee: models.Employee, period: str, evaluation=None) -> dict:
    if evaluation is None:
        evaluation = (
            db.query(models.Evaluation)
            .filter(
                models.Evaluation.employee_id == employee.id,
                models.Evaluation.status == models.EvaluationStatus.COMPLETED.value,
            )
            .order_by(models.Evaluation.evaluation_date.desc())
            .first()
        )
    base = float(employee.base_salary or 0.0)
    score = float(evaluation.overall_percentage) if evaluation else None
    bonus_pct = calculate_bonus(score)["bonus_percentage"] if score is not None else 0.0
    bonus_amount = round(base * (bonus_pct / 100.0), 2)
    allowances = 0.0
    gross = round(base + bonus_amount + allowances, 2)
    pension = round(gross * float(employee.pension_rate or 0.0), 2)
    taxable = gross - pension
    paye = calculate_paye(taxable)
    other_deductions = 0.0
    net = round(gross - pension - paye - other_deductions, 2)
    return {
        "employee_id": employee.id,
        "evaluation_id": evaluation.id if evaluation else None,
        "base_salary": round(base, 2),
        "performance_score": round(score, 2) if score is not None else None,
        "bonus_percentage": round(bonus_pct, 2),
        "bonus_amount": bonus_amount,
        "allowances": allowances,
        "gross_pay": gross,
        "paye_tax": paye,
        "pension": pension,
        "other_deductions": other_deductions,
        "net_pay": net,
        "status": "Draft",
    }


def generate_payroll_run(db: Session, period: str, created_by: str) -> models.PayrollRun:
    existing = (
        db.query(models.PayrollRun)
        .filter(models.PayrollRun.period == period)
        .first()
    )
    if existing and existing.status != "Draft":
        return existing
    if existing:
        payroll_run = existing
        db.query(models.PayrollItem).filter(
            models.PayrollItem.payroll_run_id == payroll_run.id
        ).delete(synchronize_session=False)
    else:
        payroll_run = models.PayrollRun(
            period=period,
            status="Draft",
            created_by=created_by,
        )
        db.add(payroll_run)
        db.flush()

    employees = db.query(models.Employee).filter(
        models.Employee.is_active.is_(True),
        models.Employee.base_salary > 0,
    ).all()
    for employee in employees:
        values = calculate_payroll_item(db, employee, period)
        db.add(models.PayrollItem(
            payroll_run_id=payroll_run.id,
            **values,
        ))
    db.commit()
    db.refresh(payroll_run)
    return payroll_run
