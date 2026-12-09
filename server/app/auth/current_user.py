from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.auth.tokens import read_token
from app.db.models import User
from app.db.session import get_session

bearer = HTTPBearer(auto_error=False)


def unauthorized(code: str) -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail=code, headers={"WWW-Authenticate": "Bearer"})


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    session: Session = Depends(get_session),
) -> User:
    if credentials is None:
        raise unauthorized("not_authenticated")
    user_id = read_token(credentials.credentials, "access")
    if user_id is None:
        raise unauthorized("not_authenticated")
    user = session.get(User, user_id)
    if user is None:
        raise unauthorized("not_authenticated")
    return user
