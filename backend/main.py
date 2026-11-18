import os
import jwt
from dotenv import load_dotenv

from datetime import datetime, timezone, timedelta
from pwdlib import PasswordHash
from pydantic import BaseModel, Field
from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    Float,
    String,
    DateTime,
    ForeignKey,
    Text
)
from sqlalchemy.orm import (
    declarative_base,
    sessionmaker,
    Session
)

from pydantic import BaseModel, Field


# ==========================================
# 1. DATABASE CONFIGURATION
# ==========================================
load_dotenv(
    os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        ".env.local"
    )
)
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///../emi_shield.db"
)
print("DATABASE CONFIG:", DATABASE_URL.split("://")[0])
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgresql://",
        "postgresql+psycopg2://",
        1
    )
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False}
    )
else:
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True
    )
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()
# =====================================
# USER DATABASE MODEL
# =====================================

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="user", nullable=False)
    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )
# =====================================
# AUTHENTICATION SETTINGS
# =====================================

SECRET_KEY = os.getenv("EMI_SHIELD_SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError(
        "Please set EMI_SHIELD_SECRET_KEY before starting the backend."
    )

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

password_hash = PasswordHash.recommended()


def hash_password(password: str):
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str):
    return password_hash.verify(password, hashed_password)


def create_access_token(data: dict):
    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({"exp": expire})

    return jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# =====================================
# AUTHENTICATION DEPENDENCIES
# =====================================

from fastapi.security import OAuth2PasswordBearer
from fastapi import Security

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")


def get_current_user(
    token: str = Security(oauth2_scheme),
    db: Session = Depends(get_db)
):
    credentials_exception = HTTPException(
        status_code=401,
        detail="Invalid or expired login session",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        username = payload.get("sub")

        if not username:
            raise credentials_exception

    except jwt.InvalidTokenError:
        raise credentials_exception

    user = db.query(User).filter(
        User.username == username
    ).first()

    if user is None:
        raise credentials_exception

    return user


def get_admin_user(
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    return current_user
# ==========================================
# 2. DATABASE MODELS
# ==========================================

class LoanOffer(Base):
    __tablename__ = "loan_offers"

    id = Column(Integer, primary_key=True, index=True)

    lender_name = Column(String(150), nullable=False)

    loan_amount = Column(Float, nullable=False)

    annual_interest_rate = Column(Float, nullable=False)

    tenure_months = Column(Integer, nullable=False)

    processing_fee = Column(Float, default=0)

    other_charges = Column(Float, default=0)

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )


class ComparisonHistory(Base):
    __tablename__ = "comparison_history"

    id = Column(Integer, primary_key=True, index=True)

    loan1_id = Column(
        Integer,
        ForeignKey("loan_offers.id"),
        nullable=False
    )

    loan2_id = Column(
        Integer,
        ForeignKey("loan_offers.id"),
        nullable=False
    )

    emi1 = Column(Float, nullable=False)

    emi2 = Column(Float, nullable=False)

    total_cost1 = Column(Float, nullable=False)

    total_cost2 = Column(Float, nullable=False)

    recommended_loan = Column(String(150))

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id = Column(Integer, primary_key=True, index=True)

    loan_id = Column(
        Integer,
        ForeignKey("loan_offers.id"),
        nullable=False
    )

    risk_score = Column(Float, nullable=False)

    risk_level = Column(String(50), nullable=False)

    explanation = Column(Text)

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )


class AIRecommendation(Base):
    __tablename__ = "ai_recommendations"

    id = Column(Integer, primary_key=True, index=True)

    loan1_id = Column(Integer, nullable=False)

    loan2_id = Column(Integer, nullable=False)

    recommended_loan = Column(String(150))

    explanation = Column(Text)

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )


# Create database tables
Base.metadata.create_all(bind=engine)


# ==========================================
# 3. PYDANTIC REQUEST MODELS
# ==========================================
# =====================================
# AUTHENTICATION SCHEMAS
# =====================================

class UserRegister(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: str
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    username: str
    password: str
class ChangePassword(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)
class LoanCreate(BaseModel):

    lender_name: str = Field(min_length=1, max_length=150)

    loan_amount: float = Field(gt=0)

    annual_interest_rate: float = Field(ge=0, le=100)

    tenure_months: int = Field(gt=0, le=600)

    processing_fee: float = Field(default=0, ge=0)

    other_charges: float = Field(default=0, ge=0)


class CompareRequest(BaseModel):

    loan1_id: int = Field(gt=0)

    loan2_id: int = Field(gt=0)


class RiskRequest(BaseModel):

    loan_id: int = Field(gt=0)


class RecommendationRequest(BaseModel):

    loan1_id: int = Field(gt=0)

    loan2_id: int = Field(gt=0)


# ==========================================
# 4. FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="EMI Shield API",
    description="REST API for EMI Shield loan analysis",
    version="1.0.0"
)


# Allow local Streamlit frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8501",
        "http://127.0.0.1:8501"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)
# =====================================
# USER REGISTRATION API
# =====================================

@app.post("/register")
def register_user(
    user: UserRegister,
    db: Session = Depends(get_db)
):

    existing_user = db.query(User).filter(
        (User.username == user.username) |
        (User.email == user.email)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Username or email already registered"
        )

    new_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hash_password(user.password),
        role="user"
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": "Registration successful",
        "user_id": new_user.id,
        "username": new_user.username,
        "role": new_user.role
    }
# =====================================
# USER LOGIN API
# =====================================

@app.post("/login")
def login_user(
    user: UserLogin,
    db: Session = Depends(get_db)
):

    existing_user = db.query(User).filter(
        User.username == user.username
    ).first()

    if not existing_user or not verify_password(
        user.password,
        existing_user.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password"
        )

    access_token = create_access_token({
        "sub": existing_user.username,
        "role": existing_user.role
    })

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "username": existing_user.username,
        "role": existing_user.role
    }
@app.post("/change-password")
def change_password(
    data: ChangePassword,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    if not verify_password(
        data.current_password,
        current_user.hashed_password
    ):
        raise HTTPException(
            status_code=400,
            detail="Current password is incorrect"
        )

    current_user.hashed_password = hash_password(
        data.new_password
    )

    db.commit()

    return {
        "message": "Password changed successfully"
    }
# =====================================
# SECURE ADMIN CREATION
# =====================================

@app.post("/admin/create")
def create_admin(
    username: str,
    email: str,
    password: str,
    db: Session = Depends(get_db)
):
    # Only allow admin creation when no admin exists
    admin_exists = db.query(User).filter(
        User.role == "admin"
    ).first()

    if admin_exists:
        raise HTTPException(
            status_code=403,
            detail="An admin account already exists"
        )

    existing_user = db.query(User).filter(
        (User.username == username) |
        (User.email == email)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Username or email already exists"
        )

    admin = User(
        username=username,
        email=email,
        hashed_password=hash_password(password),
        role="admin"
    )

    db.add(admin)
    db.commit()
    db.refresh(admin)

    return {
        "message": "Admin account created successfully",
        "username": admin.username,
        "role": admin.role
    }
# ==========================================
# 5. EMI CALCULATION
# ==========================================

def calculate_emi(amount, annual_rate, months):

    monthly_rate = annual_rate / (12 * 100)

    if monthly_rate == 0:
        return round(amount / months, 2)

    emi = (
        amount
        * monthly_rate
        * (1 + monthly_rate) ** months
        / ((1 + monthly_rate) ** months - 1)
    )

    return round(emi, 2)


def calculate_total_cost(loan):

    emi = calculate_emi(
        loan.loan_amount,
        loan.annual_interest_rate,
        loan.tenure_months
    )

    repayment = emi * loan.tenure_months

    return round(
        repayment
        + loan.processing_fee
        + loan.other_charges,
        2
    )


def get_loan(db, loan_id):

    loan = db.query(LoanOffer).filter(
        LoanOffer.id == loan_id
    ).first()

    if not loan:
        raise HTTPException(
            status_code=404,
            detail=f"Loan offer {loan_id} not found"
        )

    return loan


# ==========================================
# 6. HOME / HEALTH ENDPOINT
# ==========================================

@app.get("/")
def home():

    return {
        "message": "Welcome to EMI Shield API",
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health")
def health_check():

    return {"status": "healthy"}


# ==========================================
# 7. CREATE LOAN OFFER
# ==========================================

@app.post("/loans", status_code=201)
def create_loan(
    data: LoanCreate,
    db: Session = Depends(get_db)
):

    loan = LoanOffer(**data.model_dump())

    db.add(loan)
    db.commit()
    db.refresh(loan)

    return {
        "message": "Loan offer saved successfully",
        "loan_id": loan.id,
        "lender_name": loan.lender_name,
        "emi": calculate_emi(
            loan.loan_amount,
            loan.annual_interest_rate,
            loan.tenure_months
        )
    }


# ==========================================
# 8. GET ALL LOAN OFFERS
# ==========================================

@app.get("/loans")
def get_all_loans(db: Session = Depends(get_db)):

    loans = db.query(LoanOffer).order_by(
        LoanOffer.id.desc()
    ).all()

    return loans


# ==========================================
# 9. GET INDIVIDUAL LOAN
# ==========================================

@app.get("/loans/{loan_id}")
def get_single_loan(
    loan_id: int,
    db: Session = Depends(get_db)
):

    return get_loan(db, loan_id)


# ==========================================
# 10. LOAN COMPARISON API
# ==========================================

@app.post("/compare")
def compare_loans(
    data: CompareRequest,
    db: Session = Depends(get_db)
):

    if data.loan1_id == data.loan2_id:
        raise HTTPException(
            status_code=400,
            detail="Select two different loan offers"
        )

    loan1 = get_loan(db, data.loan1_id)
    loan2 = get_loan(db, data.loan2_id)

    emi1 = calculate_emi(
        loan1.loan_amount,
        loan1.annual_interest_rate,
        loan1.tenure_months
    )

    emi2 = calculate_emi(
        loan2.loan_amount,
        loan2.annual_interest_rate,
        loan2.tenure_months
    )

    cost1 = calculate_total_cost(loan1)
    cost2 = calculate_total_cost(loan2)

    if cost1 < cost2:
        winner = loan1.lender_name
    elif cost2 < cost1:
        winner = loan2.lender_name
    else:
        winner = "Both offers have equal estimated total cost"

    history = ComparisonHistory(
        loan1_id=loan1.id,
        loan2_id=loan2.id,
        emi1=emi1,
        emi2=emi2,
        total_cost1=cost1,
        total_cost2=cost2,
        recommended_loan=winner
    )

    db.add(history)
    db.commit()
    db.refresh(history)

    return {
        "comparison_id": history.id,

        "loan1": {
            "lender": loan1.lender_name,
            "emi": emi1,
            "total_cost": cost1
        },

        "loan2": {
            "lender": loan2.lender_name,
            "emi": emi2,
            "total_cost": cost2
        },

        "recommended_loan": winner
    }


# ==========================================
# 11. LOAN RISK ASSESSMENT API
# ==========================================

@app.post("/risk-assessment")
def assess_risk(
    data: RiskRequest,
    db: Session = Depends(get_db)
):

    loan = get_loan(db, data.loan_id)

    # Illustrative project scoring model.
    # This is not an official credit-risk model.

    score = (
        20
        + loan.annual_interest_rate * 1.2
        + (loan.processing_fee + loan.other_charges)
        / loan.loan_amount * 500
        + max(0, loan.tenure_months - 60) * 0.15
    )

    score = round(min(max(score, 0), 100), 2)

    if score < 35:
        level = "Low"
    elif score < 65:
        level = "Moderate"
    else:
        level = "High"

    explanation = (
        "Illustrative score based on interest rate, fees "
        "and loan tenure. It does not assess the borrower's "
        "income, repayment history or actual creditworthiness."
    )

    assessment = RiskAssessment(
        loan_id=loan.id,
        risk_score=score,
        risk_level=level,
        explanation=explanation
    )

    db.add(assessment)
    db.commit()
    db.refresh(assessment)

    return {
        "assessment_id": assessment.id,
        "lender": loan.lender_name,
        "risk_score": score,
        "risk_level": level,
        "explanation": explanation
    }


# ==========================================
# 12. AI-STYLE LOAN RECOMMENDATION API
# ==========================================

@app.post("/recommendations")
def recommend_loan(
    data: RecommendationRequest,
    db: Session = Depends(get_db)
):

    if data.loan1_id == data.loan2_id:
        raise HTTPException(
            status_code=400,
            detail="Select two different loan offers"
        )

    loan1 = get_loan(db, data.loan1_id)
    loan2 = get_loan(db, data.loan2_id)

    cost1 = calculate_total_cost(loan1)
    cost2 = calculate_total_cost(loan2)

    if cost1 < cost2:
        winner = loan1.lender_name
        explanation = (
            f"{loan1.lender_name} has the lower estimated "
            f"total repayment cost by Rs. {cost2 - cost1:.2f}."
        )

    elif cost2 < cost1:
        winner = loan2.lender_name
        explanation = (
            f"{loan2.lender_name} has the lower estimated "
            f"total repayment cost by Rs. {cost1 - cost2:.2f}."
        )

    else:
        winner = "Both offers"
        explanation = (
            "Both offers have the same estimated total cost. "
            "Consider tenure, lender terms and repayment flexibility."
        )

    record = AIRecommendation(
        loan1_id=loan1.id,
        loan2_id=loan2.id,
        recommended_loan=winner,
        explanation=explanation
    )

    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "recommendation_id": record.id,
        "recommended_loan": winner,
        "explanation": explanation,
        "estimated_total_cost_offer_1": cost1,
        "estimated_total_cost_offer_2": cost2,
        "type": "Rule-based recommendation"
    }


# ==========================================
# 13. COMPARISON HISTORY
# ==========================================

@app.get("/history")
def get_history(db: Session = Depends(get_db)):

    history = db.query(ComparisonHistory).order_by(
        ComparisonHistory.id.desc()
    ).all()

    return history


# ==========================================
# 14. RISK HISTORY
# ==========================================

@app.get("/risk-history")
def get_risk_history(db: Session = Depends(get_db)):

    return db.query(RiskAssessment).order_by(
        RiskAssessment.id.desc()
    ).all()


# ==========================================
# 15. RECOMMENDATION HISTORY
# ==========================================

@app.get("/recommendation-history")
def get_recommendation_history(
    db: Session = Depends(get_db)
):

    return db.query(AIRecommendation).order_by(
        AIRecommendation.id.desc()
    ).all()


# ==========================================
# 16. DELETE LOAN OFFER
# ==========================================
@app.delete("/loans/{loan_id}")
def delete_loan(
    loan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_admin_user)
):

    loan = get_loan(db, loan_id)

    used_in_comparison = db.query(ComparisonHistory).filter(
        (ComparisonHistory.loan1_id == loan_id) |
        (ComparisonHistory.loan2_id == loan_id)
    ).first()

    used_in_risk = db.query(RiskAssessment).filter(
        RiskAssessment.loan_id == loan_id
    ).first()

    if used_in_comparison or used_in_risk:
        raise HTTPException(
            status_code=409,
            detail="This loan has analysis history and cannot be deleted."
        )

    db.delete(loan)
    db.commit()

    return {"message": "Loan deleted successfully"}