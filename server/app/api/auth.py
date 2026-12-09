import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import rate_limit
from app.auth.current_user import get_current_user, unauthorized
from app.auth.mailer import send_confirmation
from app.auth.passwords import DUMMY_HASH, hash_password, verify_password
from app.auth.tokens import create_access_token, create_confirm_token, create_refresh_token, read_token
from app.db.session import get_session
from app.db.users import User

router = APIRouter(prefix="/auth", tags=["auth"])

TOO_MANY_ATTEMPTS = {429: {"description": "Too many attempts, see the Retry-After header"}}
logger = logging.getLogger("area.auth")


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str


class ResendRequest(BaseModel):
    email: str = Field(max_length=320)


class UserResponse(BaseModel):
    id: int
    email: str


class TokensResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class StatusResponse(BaseModel):
    status: str


def tokens_for(user_id: int) -> TokensResponse:
    return TokensResponse(access_token=create_access_token(user_id), refresh_token=create_refresh_token(user_id))


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def limit(action: str, ip: str, email: str) -> None:
    retry_after = max(rate_limit.hit(f"{action}:ip:{ip}"), rate_limit.hit(f"{action}:email:{email}"))
    if retry_after > 0:
        logger.warning("%s rate limited email=%s ip=%s", action, email, ip)
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            detail="too_many_attempts",
            headers={"Retry-After": str(retry_after)},
        )


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "Email already registered"}, **TOO_MANY_ATTEMPTS},
)
def register(
    body: RegisterRequest, request: Request, background: BackgroundTasks, session: Session = Depends(get_session)
) -> UserResponse:
    email = body.email.lower()
    ip = client_ip(request)
    limit("register", ip, email)
    user = User(email=email, password_hash=hash_password(body.password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        logger.info("register refused email=%s ip=%s reason=email_taken", email, ip)
        raise HTTPException(status.HTTP_409_CONFLICT, detail="email_already_registered")
    logger.info("register success email=%s ip=%s", email, ip)
    background.add_task(send_confirmation, user.email, create_confirm_token(user.id))
    return UserResponse(id=user.id, email=user.email)


@router.get("/confirm", responses={400: {"description": "Invalid or expired confirmation link"}})
def confirm(token: str, session: Session = Depends(get_session)) -> StatusResponse:
    user_id = read_token(token, "confirm")
    user = session.get(User, user_id) if user_id is not None else None
    if user is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="invalid_confirmation_link")
    user.is_confirmed = True
    session.commit()
    return StatusResponse(status="confirmed")


@router.post("/resend-confirmation", status_code=status.HTTP_202_ACCEPTED, responses=TOO_MANY_ATTEMPTS)
def resend_confirmation(
    body: ResendRequest, request: Request, background: BackgroundTasks, session: Session = Depends(get_session)
) -> StatusResponse:
    email = body.email.lower()
    limit("resend", client_ip(request), email)
    user = session.scalar(select(User).where(User.email == email))
    if user is not None and not user.is_confirmed:
        background.add_task(send_confirmation, user.email, create_confirm_token(user.id))
    return StatusResponse(status="accepted")


@router.post(
    "/login",
    responses={
        401: {"description": "Invalid email or password"},
        403: {"description": "Email not confirmed"},
        **TOO_MANY_ATTEMPTS,
    },
)
def login(body: LoginRequest, request: Request, session: Session = Depends(get_session)) -> TokensResponse:
    email = body.email.lower()
    ip = client_ip(request)
    limit("login", ip, email)
    user = session.scalar(select(User).where(User.email == email))
    if user is None:
        verify_password(body.password, DUMMY_HASH)
        logger.info("login failed email=%s ip=%s reason=unknown_email", email, ip)
        raise unauthorized("invalid_credentials")
    if not verify_password(body.password, user.password_hash):
        logger.info("login failed email=%s ip=%s reason=wrong_password", email, ip)
        raise unauthorized("invalid_credentials")
    if not user.is_confirmed:
        logger.info("login refused email=%s ip=%s reason=not_confirmed", email, ip)
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="email_not_confirmed")
    logger.info("login success email=%s ip=%s", email, ip)
    return tokens_for(user.id)


@router.post("/refresh", responses={401: {"description": "Invalid refresh token"}})
def refresh(body: RefreshRequest, session: Session = Depends(get_session)) -> TokensResponse:
    user_id = read_token(body.refresh_token, "refresh")
    if user_id is None or session.get(User, user_id) is None:
        raise unauthorized("invalid_refresh_token")
    return tokens_for(user_id)


@router.get("/me", responses={401: {"description": "Not authenticated"}})
def me(user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse(id=user.id, email=user.email)
