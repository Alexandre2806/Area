import os
import tempfile

os.environ["TOKEN_ENCRYPTION_KEY"] = "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY="
os.environ["JWT_SECRET"] = "test-secret-with-at-least-32-characters"
os.environ["GOOGLE_CLIENT_ID"] = "test-google-id"
os.environ["GOOGLE_CLIENT_SECRET"] = "test-google-secret"
os.environ["DISCORD_CLIENT_ID"] = ""
os.environ["DISCORD_CLIENT_SECRET"] = ""
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/test.db")

import pytest
from alembic import command
from alembic.config import Config

from app.auth import mailer, rate_limit
from app.db.session import SessionLocal, engine


@pytest.fixture
def alembic_config():
    return Config("alembic.ini")


@pytest.fixture
def db(alembic_config):
    command.upgrade(alembic_config, "head")
    with SessionLocal() as session:
        yield session
    engine.dispose()
    command.downgrade(alembic_config, "base")


class FakeSMTP:
    outbox: list = []

    def __init__(self, host, port, timeout):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def send_message(self, message):
        FakeSMTP.outbox.append(message)


@pytest.fixture(autouse=True)
def outbox(monkeypatch):
    FakeSMTP.outbox = []
    monkeypatch.setattr(mailer.smtplib, "SMTP", FakeSMTP)
    return FakeSMTP.outbox


@pytest.fixture(autouse=True)
def clear_rate_limit():
    rate_limit.ATTEMPTS.clear()
