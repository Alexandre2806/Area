import os
import tempfile

os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/test.db")

import pytest
from alembic import command
from alembic.config import Config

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
