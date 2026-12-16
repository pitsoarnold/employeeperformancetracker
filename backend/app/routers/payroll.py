import csv
import io

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app import models, schemas
from app.auth import get_current_user
from app.database import get_db
from app.payroll import generate_payroll_run


router = APIRouter(prefix="/api/payroll", tags=["payroll"])


def require_payroll_admin(current_user: models.AdminUser) -> None:
    if current_user.role not in {"admin", "hr"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Payroll access is restricted to HR and administrators")


@router.get("/runs", response_model=list[schemas.PayrollRunOut])
def list_runs(db: Session = Depends(get_db), current_user: models.AdminUser = Depends(get_current_user)):
    require_payroll_admin(current_user)
    return db.query(models.PayrollRun).order_by(models.PayrollRun.created_at.desc()).all()


@router.post("/runs", response_model=schemas.PayrollRunOut, status_code=status.HTTP_201_CREATED)
def create_run(
    create: schemas.PayrollRunCreate,
    db: Session = Depends(get_db),
    current_user: models.AdminUser = Depends(get_current_user),
):
    require_payroll_admin(current_user)
    payroll_run = generate_payroll_run(db, create.period, current_user.email)
    return payroll_run


@router.get("/runs/{run_id}", response_model=schemas.PayrollRunOut)
def get_run(run_id: int, db: Session = Depends(get_db), current_user: models.AdminUser = Depends(get_current_user)):
    require_payroll_admin(current_user)
    payroll_run = db.query(models.PayrollRun).filter(models.PayrollRun.id == run_id).first()
    if not payroll_run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll run not found")
    return payroll_run


@router.post("/runs/{run_id}/process", response_model=schemas.PayrollRunOut)
def process_run(run_id: int, db: Session = Depends(get_db), current_user: models.AdminUser = Depends(get_current_user)):
    require_payroll_admin(current_user)
    payroll_run = db.query(models.PayrollRun).filter(models.PayrollRun.id == run_id).first()
    if not payroll_run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll run not found")
    if payroll_run.status == "Draft":
        payroll_run.status = "Processed"
        db.commit()
        db.refresh(payroll_run)
    return payroll_run


@router.post("/runs/{run_id}/mark-paid", response_model=schemas.PayrollRunOut)
def mark_paid(run_id: int, db: Session = Depends(get_db), current_user: models.AdminUser = Depends(get_current_user)):
    require_payroll_admin(current_user)
    payroll_run = db.query(models.PayrollRun).filter(models.PayrollRun.id == run_id).first()
    if not payroll_run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll run not found")
    if payroll_run.status == "Processed":
        from datetime import datetime

        payroll_run.status = "Paid"
        payroll_run.processed_at = datetime.now()
        db.commit()
        db.refresh(payroll_run)
    return payroll_run


@router.get("/my-payslips", response_model=list[schemas.PayslipOut])
def my_payslips(db: Session = Depends(get_db), current_user: models.AdminUser = Depends(get_current_user)):
    if current_user.role != "employee":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only employees can view their own payslips")
    employee = db.query(models.Employee).filter(models.Employee.email == current_user.email).first()
    if not employee:
        return []
    settings = db.query(models.Settings).filter(models.Settings.id == 1).first()
    company_name = settings.firm_name if settings else "WPS"
    items = db.query(models.PayrollItem).filter(models.PayrollItem.employee_id == employee.id).all()
    return [
        schemas.PayslipOut(
            company_name=company_name,
            employee_id=employee.id,
            employee_name=employee.name,
            department=employee.department,
            period=db.query(models.PayrollRun).filter(models.PayrollRun.id == item.payroll_run_id).first().period,
            item=item,
        )
        for item in items
    ]


@router.get("/items/{item_id}/payslip", response_model=schemas.PayslipOut)
def get_payslip(item_id: int, db: Session = Depends(get_db), current_user: models.AdminUser = Depends(get_current_user)):
    require_payroll_admin(current_user)
    item = db.query(models.PayrollItem).filter(models.PayrollItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payslip not found")
    employee = db.query(models.Employee).filter(models.Employee.id == item.employee_id).first()
    payroll_run = db.query(models.PayrollRun).filter(models.PayrollRun.id == item.payroll_run_id).first()
    settings = db.query(models.Settings).filter(models.Settings.id == 1).first()
    return schemas.PayslipOut(
        company_name=settings.firm_name if settings else "WPS",
        employee_id=employee.id,
        employee_name=employee.name,
        department=employee.department,
        period=payroll_run.period,
        item=item,
    )


@router.get("/runs/{run_id}/export.csv")
def export_csv(run_id: int, db: Session = Depends(get_db), current_user: models.AdminUser = Depends(get_current_user)):
    require_payroll_admin(current_user)
    payroll_run = db.query(models.PayrollRun).filter(models.PayrollRun.id == run_id).first()
    if not payroll_run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll run not found")
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Employee", "Base Salary", "Performance", "Bonus %", "Bonus", "Gross", "PAYE", "Pension", "Net", "Status"])
    for item in payroll_run.items:
        employee = db.query(models.Employee).filter(models.Employee.id == item.employee_id).first()
        writer.writerow([
            employee.name if employee else item.employee_id,
            item.base_salary,
            item.performance_score,
            item.bonus_percentage,
            item.bonus_amount,
            item.gross_pay,
            item.paye_tax,
            item.pension,
            item.net_pay,
            item.status,
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=payroll-{payroll_run.period}.csv"},
    )
