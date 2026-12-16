from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Literal
from datetime import date, datetime

# ---------- Auth ----------
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=72)
    department: str = Field(..., min_length=2, max_length=100)
    job_title: str = Field(..., min_length=2, max_length=120)

class AccountCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=72)
    role: Literal["admin", "hr", "supervisor", "employee"]
    department: Optional[str] = None
    job_title: Optional[str] = None

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    password: str = Field(..., min_length=8, max_length=72)

class AccountOut(BaseModel):
    id: str
    name: str
    email: EmailStr
    role: str
    is_approved: bool
    is_active: bool
    password_reset_requested: bool
    department: Optional[str]
    job_title: Optional[str]

class AuthenticatedUser(BaseModel):
    id: str
    name: str
    email: EmailStr
    role: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: AuthenticatedUser

# ---------- Employee ----------
class EmployeeBase(BaseModel):
    name: str
    email: EmailStr
    department: str
    job_title: str
    branch: Optional[str] = None
    supervisor_id: Optional[int] = None
    base_salary: float = 0.0
    bank_account: Optional[str] = None
    tax_number: Optional[str] = None
    pension_rate: float = 0.0

class EmployeeCreate(EmployeeBase):
    pass

class EmployeeUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    department: Optional[str] = None
    job_title: Optional[str] = None
    branch: Optional[str] = None
    supervisor_id: Optional[int] = None
    base_salary: Optional[float] = None
    bank_account: Optional[str] = None
    tax_number: Optional[str] = None
    pension_rate: Optional[float] = None

class EmployeeOut(EmployeeBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

# ---------- Evaluation ----------
class DimensionScoreCreate(BaseModel):
    dimension_name: str
    score: float = Field(..., ge=1.0, le=5.0)
    comment: Optional[str] = None
    weight: float = 1.0

class EvaluationCreate(BaseModel):
    employee_id: int
    evaluation_date: date
    overall_comment: Optional[str] = None
    dimensions: List[DimensionScoreCreate]
    supervisor_id: Optional[int] = None

class EvaluationStageSubmit(BaseModel):
    dimensions: List[DimensionScoreCreate] = Field(..., min_length=1)
    overall_comment: Optional[str] = None

class DimensionScoreOut(BaseModel):
    id: int
    dimension_name: str
    score: float
    comment: Optional[str]
    weight: float

    class Config:
        from_attributes = True

class EvaluationOut(BaseModel):
    id: int
    employee_id: int
    evaluation_date: date
    overall_score: float
    overall_percentage: float
    overall_comment: Optional[str]
    created_by: str
    created_at: datetime
    dimensions: List[DimensionScoreOut]
    status: Literal["Draft", "Pending Supervisor", "Pending HR", "Completed"] = "Draft"
    supervisor_id: Optional[int] = None
    employee_self_rating: Optional[List[DimensionScoreCreate]] = None
    supervisor_rating: Optional[List[DimensionScoreCreate]] = None
    hr_final_rating: Optional[List[DimensionScoreCreate]] = None

    class Config:
        from_attributes = True

class FeedbackCreate(BaseModel):
    relationship: Literal["HR", "Supervisor", "Self"]
    ratings: List[DimensionScoreCreate] = Field(..., min_length=1)
    comment: Optional[str] = None

class FeedbackOut(BaseModel):
    id: int
    evaluation_id: int
    reviewer_id: int
    relationship: Literal["HR", "Supervisor", "Self"] = Field(validation_alias="reviewer_relationship")
    ratings: List[DimensionScoreCreate]
    comment: Optional[str]
    submitted_at: datetime

    class Config:
        from_attributes = True

class FeedbackAggregate(BaseModel):
    relationship: Literal["HR", "Supervisor", "Self"]
    average_score: float
    response_count: int

class IncentiveResult(BaseModel):
    performance_percentage: float
    bonus_percentage: float
    eligible: bool
    band: str
    explanation: str

class SettingsOut(BaseModel):
    firm_name: str
    deployment_mode: Literal["local", "lan", "cloud"]
    server_url: Optional[str] = None

class SettingsUpdate(BaseModel):
    firm_name: str = Field(..., min_length=1, max_length=160)
    deployment_mode: Literal["local", "lan", "cloud"]
    server_url: Optional[str] = None

class EvaluationWorkflowItem(BaseModel):
    id: int
    employee_id: int
    employee_name: str
    evaluation_date: date
    status: Literal["Draft", "Pending Supervisor", "Pending HR", "Completed"]

# ---------- Dashboard ----------
class DepartmentBreakdown(BaseModel):
    department: str
    average_score: float
    employee_count: int

class DashboardSummary(BaseModel):
    total_employees: int
    average_score: float
    evaluation_count: int
    department_breakdown: List[DepartmentBreakdown]

class ReportCreate(BaseModel):
    workplan_id: int
    summary: str = Field(..., min_length=10, max_length=5000)
    completed_tasks: List[str]

class ReportOut(BaseModel):
    id: int
    workplan_id: int
    summary: str
    completed_tasks: List[str]
    self_reported_percentage: float
    submitted_at: datetime

    class Config:
        from_attributes = True

class WorkplanTask(BaseModel):
    title: str
    owner_role: Literal["employee", "supervisor", "hr"] = "employee"
    start_date: Optional[date] = None
    due_date: Optional[date] = None
    status: Literal["Not Started", "In Progress", "Complete", "Blocked"] = "Not Started"
    kpi: Optional[str] = None
    action: Optional[str] = None
    challenge: Optional[str] = None
    resolution: Optional[str] = None


class WorkplanCreate(BaseModel):
    employee_id: int
    title: str = Field(..., min_length=3, max_length=160)
    period: str = Field(..., min_length=3, max_length=40)
    tasks: List[WorkplanTask | str] = Field(..., min_length=1, max_length=50)

class WorkplanOut(BaseModel):
    id: int
    employee_id: int
    employee_name: str
    title: str
    period: str
    tasks: List[WorkplanTask]
    created_at: datetime
    report: Optional[ReportOut] = None

class PayrollRunCreate(BaseModel):
    period: str = Field(..., pattern=r"^\d{4}-\d{2}$")

class PayrollItemOut(BaseModel):
    id: int
    payroll_run_id: int
    employee_id: int
    evaluation_id: Optional[int] = None
    base_salary: float
    performance_score: Optional[float] = None
    bonus_percentage: Optional[float] = None
    bonus_amount: Optional[float] = None
    allowances: float
    gross_pay: float
    paye_tax: float
    pension: float
    other_deductions: float
    net_pay: float
    status: str

    class Config:
        from_attributes = True

class PayrollRunOut(BaseModel):
    id: int
    period: str
    status: str
    created_by: str
    created_at: datetime
    processed_at: Optional[datetime] = None
    items: List[PayrollItemOut] = []

    class Config:
        from_attributes = True

class PayrollSummary(BaseModel):
    gross_pay: float
    paye_tax: float
    pension: float
    net_pay: float

class PayslipOut(BaseModel):
    company_name: str
    employee_id: int
    employee_name: str
    department: str
    period: str
    item: PayrollItemOut

class PerformanceOverview(BaseModel):
    employee_id: int
    employee_name: str
    department: str
    workplan_id: Optional[int] = None
    workplan_title: Optional[str] = None
    self_reported_percentage: Optional[float] = None
    supervisor_score: Optional[float] = None
    performance_index: Optional[float] = None


class Token(BaseModel):
    access_token: str
    token_type: str