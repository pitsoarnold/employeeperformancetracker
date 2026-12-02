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
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    evaluations = relationship("Evaluation", back_populates="employee", cascade="all, delete-orphan")
    workplans = relationship("Workplan", back_populates="employee", cascade="all, delete-orphan")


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

    employee = relationship("Employee", back_populates="evaluations")
    dimensions = relationship("DimensionScore", back_populates="evaluation", cascade="all, delete-orphan")

class DimensionScore(Base):
    __tablename__ = "dimension_scores"

    id = Column(Integer, primary_key=True, index=True)
    evaluation_id = Column(Integer, ForeignKey("evaluations.id"), nullable=False)
    dimension_name = Column(String, nullable=False)
    score = Column(Integer, nullable=False)  # 1-5
    comment = Column(Text, nullable=True)
    weight = Column(Float, default=1.0, nullable=False)

    evaluation = relationship("Evaluation", back_populates="dimensions")