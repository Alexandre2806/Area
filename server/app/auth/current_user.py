from fastapi import HTTPException

from app.db.models import User


def get_current_user() -> User:
    raise HTTPException(status_code=401, detail="not_authenticated")
