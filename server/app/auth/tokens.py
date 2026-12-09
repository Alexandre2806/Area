from datetime import UTC, datetime, timedelta

import jwt

from app import settings

ALGORITHM = "HS256"


def get_secret() -> str:
    if len(settings.JWT_SECRET) < 32:
        raise RuntimeError("JWT_SECRET must be set and at least 32 characters long")
    return settings.JWT_SECRET


def create_token(user_id: int, token_type: str, lifetime: timedelta) -> str:
    now = datetime.now(UTC)
    payload = {"sub": str(user_id), "type": token_type, "iat": now, "exp": now + lifetime}
    return jwt.encode(payload, get_secret(), algorithm=ALGORITHM)


def create_access_token(user_id: int) -> str:
    return create_token(user_id, "access", timedelta(minutes=settings.ACCESS_TOKEN_MINUTES))


def create_refresh_token(user_id: int) -> str:
    return create_token(user_id, "refresh", timedelta(days=settings.REFRESH_TOKEN_DAYS))


def create_confirm_token(user_id: int) -> str:
    return create_token(user_id, "confirm", timedelta(hours=settings.CONFIRM_TOKEN_HOURS))


def read_token(token: str, token_type: str) -> int | None:
    try:
        payload = jwt.decode(token, get_secret(), algorithms=[ALGORITHM], options={"require": ["sub", "type", "exp"]})
    except jwt.InvalidTokenError:
        return None
    if payload["type"] != token_type or not payload["sub"].isdigit():
        return None
    return int(payload["sub"])
