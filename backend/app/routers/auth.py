from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app import models, schemas
from app.database import get_db
from app.auth import authenticate_user, create_access_token, get_current_user
from app.crud import get_user_by_email
from app.security import get_password_hash

router = APIRouter(prefix="/api/auth", tags=["auth"])

def require_admin(current_user: models.AdminUser = Depends(get_current_user)):
    if current_user.role not in {"admin", "hr"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator or HR access required")
    return current_user


def account_response(user: models.AdminUser) -> schemas.AccountOut:
    return schemas.AccountOut(
        id=str(user.id),
        name=user.full_name or user.email.split("@", maxsplit=1)[0],
        email=user.email,
        role=user.role,
        is_approved=user.is_approved,
        is_active=user.is_active,
        password_reset_requested=user.password_reset_requested,
        department=user.department,
        job_title=user.job_title,
    )


@router.post("/login", response_model=schemas.TokenResponse)
def login_for_access_token(form_data: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = authenticate_user(db, form_data.email, form_data.password)
    if not user or not user.is_active or not user.is_approved:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password, or account awaiting approval",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(
        data={"sub": user.email}
    )
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": str(user.id),
            "name": user.full_name or user.email.split("@", maxsplit=1)[0],
            "email": user.email,
            "role": user.role,
        },
    }


@router.post("/register", status_code=status.HTTP_202_ACCEPTED)
def register_employee(form_data: schemas.RegisterRequest, db: Session = Depends(get_db)):
    if get_user_by_email(db, form_data.email):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")

    user = models.AdminUser(
        email=form_data.email,
        hashed_password=get_password_hash(form_data.password),
        full_name=form_data.name,
        role="employee",
        is_approved=False,
        department=form_data.department,
        job_title=form_data.job_title,
    )
    db.add(user)
    db.commit()
    return {"message": "Registration submitted. An administrator must approve your account before you can sign in."}


@router.post("/forgot-password")
def request_password_reset(form_data: schemas.ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = get_user_by_email(db, form_data.email)
    if user:
        user.password_reset_requested = True
        db.commit()
    return {
        "message": "If this account exists, its password reset request has been sent to the WPS administrator."
    }


@router.get("/accounts", response_model=list[schemas.AccountOut])
def list_accounts(
    db: Session = Depends(get_db),
    current_user: models.AdminUser = Depends(require_admin),
):
    return [account_response(user) for user in db.query(models.AdminUser).order_by(models.AdminUser.email).all()]


@router.post("/accounts", response_model=schemas.AccountOut, status_code=status.HTTP_201_CREATED)
def create_account(
    form_data: schemas.AccountCreate,
    db: Session = Depends(get_db),
    current_user: models.AdminUser = Depends(require_admin),
):
    if get_user_by_email(db, form_data.email):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")
    if form_data.role == "employee" and not (form_data.department and form_data.job_title):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Employee accounts require a department and job title")

    user = models.AdminUser(
        email=form_data.email,
        hashed_password=get_password_hash(form_data.password),
        full_name=form_data.name,
        role=form_data.role,
        is_approved=True,
        department=form_data.department,
        job_title=form_data.job_title,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return account_response(user)


@router.post("/accounts/{user_id}/approve", response_model=schemas.AccountOut)
def approve_account(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.AdminUser = Depends(require_admin),
):
    user = db.query(models.AdminUser).filter(models.AdminUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    if user.role == "employee" and user.department and user.job_title:
        employee = db.query(models.Employee).filter(models.Employee.email == user.email).first()
        if not employee:
            db.add(
                models.Employee(
                    name=user.full_name,
                    email=user.email,
                    department=user.department,
                    job_title=user.job_title,
                )
            )
    user.is_approved = True
    db.commit()
    db.refresh(user)
    return account_response(user)


@router.post("/accounts/{user_id}/reset-password", response_model=schemas.AccountOut)
def reset_account_password(
    user_id: int,
    form_data: schemas.ResetPasswordRequest,
    db: Session = Depends(get_db),
    current_user: models.AdminUser = Depends(require_admin),
):
    user = db.query(models.AdminUser).filter(models.AdminUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    user.hashed_password = get_password_hash(form_data.password)
    user.password_reset_requested = False
    db.commit()
    db.refresh(user)
    return account_response(user)