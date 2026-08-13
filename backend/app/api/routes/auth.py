from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.core.security import verify_password, get_password_hash, create_access_token
from app.crud.user import get_user_by_email, create_user
from app.schemas.user import UserCreate, UserLogin, UserResponse, Token
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED, summary="Register New User")
def register_user(
    user_in: UserCreate,
    db: Session = Depends(get_db)
):
    """
    Register a new user account.
    - Validates email address format
    - Ensures email is unique
    - Stores securely hashed password
    """
    existing_user = get_user_by_email(db, email=user_in.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email address already exists."
        )

    hashed_pw = get_password_hash(user_in.password)
    new_user = create_user(
        db,
        name=user_in.name,
        email=user_in.email,
        password_hash=hashed_pw
    )
    return new_user

@router.post("/login", response_model=Token, summary="User Login")
def login_user(
    login_in: UserLogin,
    db: Session = Depends(get_db)
):
    """
    Authenticate user credentials via JSON body and issue a JWT access token.
    """
    user = get_user_by_email(db, email=login_in.email)
    if not user or not verify_password(login_in.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(subject=user.id)
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=user
    )

@router.get("/me", response_model=UserResponse, summary="Get Current User Profile")
def read_current_user(
    current_user: User = Depends(get_current_user)
):
    """
    Protected endpoint that returns the profile details of the currently authenticated user.
    """
    return current_user
