from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import date, datetime

# ---------- Auth ----------
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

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

class EmployeeCreate(EmployeeBase):
    pass

class EmployeeUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    department: Optional[str] = None
    job_title: Optional[str] = None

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
    score: int = Field(..., ge=1, le=5)
    comment: Optional[str] = None
    weight: float = 1.0

class EvaluationCreate(BaseModel):
    employee_id: int
    evaluation_date: date
    overall_comment: Optional[str] = None
    dimensions: List[DimensionScoreCreate]

class DimensionScoreOut(BaseModel):
    id: int
    dimension_name: str
    score: int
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

    class Config:
        from_attributes = True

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


class Token(BaseModel):
    access_token: str
    token_type: str