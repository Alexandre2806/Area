import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import settings
from app.auth.tokens import ALGORITHM, get_secret
from app.db.events import SeenEvent

USED_STATES = "oauth_state"


@dataclass(frozen=True)
class UsedState:
    user_id: int
    return_to: str


def create_state(user_id: int, service: str, return_to: str = "") -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "type": "oauth_state",
        "service": service,
        "return_to": return_to,
        "nonce": secrets.token_urlsafe(16),
        "iat": now,
        "exp": now + timedelta(minutes=settings.OAUTH_STATE_MINUTES),
    }
    return jwt.encode(payload, get_secret(), algorithm=ALGORITHM)


def use_state(session: Session, state: str, service: str) -> UsedState | None:
    required = ["sub", "type", "service", "nonce", "exp"]
    try:
        payload = jwt.decode(state, get_secret(), algorithms=[ALGORITHM], options={"require": required})
    except jwt.InvalidTokenError:
        return None
    if payload["type"] != "oauth_state" or payload["service"] != service or not payload["sub"].isdigit():
        return None
    session.add(SeenEvent(hook_id=USED_STATES, event_id=payload["nonce"]))
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return None
    return UsedState(user_id=int(payload["sub"]), return_to=payload.get("return_to", ""))
