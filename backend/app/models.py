from enum import Enum

from sqlalchemy import Column, Integer, String, Float, Text, Date, DateTime, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base

class AdminUser(Base):
    __tablename__ = "admin_users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=False, default="")
    role = Column(String, nullable=False, default="admin", server_default="admin")
    is_approved = Column(Boolean, nullable=False, default=True, server_default="1")
    is_active = Column(Boolean, nullable=False, default=True, server_default="1")
    department = Column(String, nullable=True)
    job_title = Column(String, nullable=True)
    password_reset_requested = Column(Boolean, nullable=False, default=False, server_default="0")


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    department = Column(String, nullable=False)
    job_title = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)  # soft delete
    branch = Column(String, nullable=True, index=True)
    supervisor_id = Column(Integer, ForeignKey("admin_users.id"), nullable=True, index=True)
    base_salary = Column(Float, nullable=False, default=0.0, server_default="0")
    bank_account = Column(String, nullable=True)
    tax_number = Column(String, nullable=True)
    pension_rate = Column(Float, nullable=False, default=0.0, server_default="0")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    evaluations = relationship("Evaluation", back_populates="employee", cascade="all, delete-orphan")
    workplans = relationship("Workplan", back_populates="employee", cascade="all, delete-orphan")
    supervisor = relationship("AdminUser", foreign_keys=[supervisor_id])


class Settings(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, default=1)
    firm_name = Column(String, nullable=False, default="WPS")
    deployment_mode = Column(String, nullable=False, default="local")
    server_url = Column(String, nullable=True)


class Workplan(Base):
    __tablename__ = "workplans"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False, index=True)
    title = Column(String, nullable=False)
    period = Column(String, nullable=False)
    tasks = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    employee = relationship("Employee", back_populates="workplans")
    report = relationship("Report", back_populates="workplan", uselist=False, cascade="all, delete-orphan")


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    workplan_id = Column(Integer, ForeignKey("workplans.id"), nullable=False, unique=True)
    summary = Column(Text, nullable=False)
    completed_tasks = Column(JSON, nullable=False)
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())

    workplan = relationship("Workplan", back_populates="report")

class EvaluationStatus(str, Enum):
    DRAFT = "Draft"
    PENDING_SUPERVISOR = "Pending Supervisor"
    PENDING_HR = "Pending HR"
    COMPLETED = "Completed"


class Evaluation(Base):
    __tablename__ = "evaluations"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    evaluation_date = Column(Date, nullable=False)
    overall_score = Column(Float, nullable=False)
    overall_percentage = Column(Float, nullable=False)
    overall_comment = Column(Text, nullable=True)
    created_by = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    status = Column(String, nullable=False, default=EvaluationStatus.DRAFT.value, server_default=EvaluationStatus.DRAFT.value)
    supervisor_id = Column(Integer, ForeignKey("admin_users.id"), nullable=True, index=True)
    employee_self_rating = Column(JSON, nullable=True)
    supervisor_rating = Column(JSON, nullable=True)
    hr_final_rating = Column(JSON, nullable=True)

    employee = relationship("Employee", back_populates="evaluations")
    dimensions = relationship("DimensionScore", back_populates="evaluation", cascade="all, delete-orphan")
    supervisor = relationship("AdminUser", foreign_keys=[supervisor_id])
    feedback = relationship("Feedback", back_populates="evaluation", cascade="all, delete-orphan")


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, index=True)
    evaluation_id = Column(Integer, ForeignKey("evaluations.id"), nullable=False, index=True)
    reviewer_id = Column(Integer, ForeignKey("admin_users.id"), nullable=False, index=True)
    reviewer_relationship = Column("relationship", String, nullable=False)
    ratings = Column(JSON, nullable=False)
    comment = Column(Text, nullable=True)
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())

    evaluation = relationship("Evaluation", back_populates="feedback")
    reviewer = relationship("AdminUser")


class PayrollRun(Base):
    __tablename__ = "payroll_runs"

    id = Column(Integer, primary_key=True, index=True)
    period = Column(String, nullable=False, index=True)
    status = Column(String, nullable=False, default="Draft", server_default="Draft")
    created_by = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)

    items = relationship("PayrollItem", back_populates="payroll_run", cascade="all, delete-orphan")


class PayrollItem(Base):
    __tablename__ = "payroll_items"

    id = Column(Integer, primary_key=True, index=True)
    payroll_run_id = Column(Integer, ForeignKey("payroll_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False, index=True)
    evaluation_id = Column(Integer, ForeignKey("evaluations.id"), nullable=True, index=True)
    base_salary = Column(Float, nullable=False)
    performance_score = Column(Float, nullable=True)
    bonus_percentage = Column(Float, nullable=True)
    bonus_amount = Column(Float, nullable=True)
    allowances = Column(Float, nullable=False, default=0.0)
    gross_pay = Column(Float, nullable=False)
    paye_tax = Column(Float, nullable=False, default=0.0)
    pension = Column(Float, nullable=False, default=0.0)
    other_deductions = Column(Float, nullable=False, default=0.0)
    net_pay = Column(Float, nullable=False)
    status = Column(String, nullable=False, default="Draft", server_default="Draft")

    payroll_run = relationship("PayrollRun", back_populates="items")
    employee = relationship("Employee")
    evaluation = relationship("Evaluation")

class DimensionScore(Base):
    __tablename__ = "dimension_scores"

    id = Column(Integer, primary_key=True, index=True)
    evaluation_id = Column(Integer, ForeignKey("evaluations.id"), nullable=False)
    dimension_name = Column(String, nullable=False)
    score = Column(Float, nullable=False)  # 1.0-5.0
    comment = Column(Text, nullable=True)
    weight = Column(Float, default=1.0, nullable=False)

    evaluation = relationship("Evaluation", back_populates="dimensions")