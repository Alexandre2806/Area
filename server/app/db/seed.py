from argon2 import PasswordHasher
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Subscription, User
from app.db.session import SessionLocal

DEMO_PASSWORD = "demo1234"

DEMO_USERS = [
    {"email": "demo@area.local", "is_confirmed": True},
    {"email": "pending@area.local", "is_confirmed": False},
]

DEMO_SUBSCRIPTIONS = [
    {
        "email": "demo@area.local",
        "service": "google",
        "access_token": "demo-google-access-token",
        "refresh_token": "demo-google-refresh-token",
        "scopes": "https://www.googleapis.com/auth/gmail.send",
    },
]


def seed(session: Session) -> None:
    hasher = PasswordHasher()
    for data in DEMO_USERS:
        if session.scalar(select(User).where(User.email == data["email"])) is None:
            session.add(User(password_hash=hasher.hash(DEMO_PASSWORD), **data))
    session.flush()
    for data in DEMO_SUBSCRIPTIONS:
        user = session.scalar(select(User).where(User.email == data["email"]))
        exists = select(Subscription).where(Subscription.user_id == user.id, Subscription.service == data["service"])
        if session.scalar(exists) is None:
            fields = {key: value for key, value in data.items() if key != "email"}
            session.add(Subscription(user_id=user.id, **fields))
    session.commit()


if __name__ == "__main__":
    with SessionLocal() as session:
        seed(session)
    print("Données de démo chargées.")
