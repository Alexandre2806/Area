from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user, unauthorized
from app.auth.passwords import DUMMY_HASH, hash_password, verify_password
from app.auth.tokens import create_access_token, create_refresh_token, read_token
from app.db.session import get_session
from app.db.users import User

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str


class UserResponse(BaseModel):
    id: int
    email: str


class TokensResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


def tokens_for(user_id: int) -> TokensResponse:
    return TokensResponse(access_token=create_access_token(user_id), refresh_token=create_refresh_token(user_id))


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, session: Session = Depends(get_session)) -> UserResponse:
    user = User(email=body.email.lower(), password_hash=hash_password(body.password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, detail="email already registered")
    return UserResponse(id=user.id, email=user.email)


@router.post("/login")
def login(body: LoginRequest, session: Session = Depends(get_session)) -> TokensResponse:
    user = session.scalar(select(User).where(User.email == body.email.lower()))
    if user is None:
        verify_password(body.password, DUMMY_HASH)
        raise unauthorized("invalid email or password")
    if not verify_password(body.password, user.password_hash):
        raise unauthorized("invalid email or password")
    return tokens_for(user.id)


@router.post("/refresh")
def refresh(body: RefreshRequest, session: Session = Depends(get_session)) -> TokensResponse:
    user_id = read_token(body.refresh_token, "refresh")
    if user_id is None or session.get(User, user_id) is None:
        raise unauthorized("invalid token")
    return tokens_for(user_id)


@router.get("/me")
def me(user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse(id=user.id, email=user.email)
