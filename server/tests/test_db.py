import pytest
from alembic import command
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError

from app.db.models import SeenEvent, Subscription, User
from app.db.seed import seed
from app.db.session import engine, get_session


def test_migrations_replay_from_zero(alembic_config):
    command.upgrade(alembic_config, "head")
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")
    assert {"users", "subscriptions", "seen_events"} <= set(inspect(engine).get_table_names())
    command.downgrade(alembic_config, "base")


def test_same_event_is_kept_once(db):
    db.add(SeenEvent(hook_id="workflow:1", event_id="2026-12-07T09:00"))
    db.commit()
    db.add(SeenEvent(hook_id="workflow:1", event_id="2026-12-07T09:00"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
    db.add(SeenEvent(hook_id="workflow:2", event_id="2026-12-07T09:00"))
    db.commit()
    assert db.scalar(select(func.count()).select_from(SeenEvent)) == 2


def test_email_is_unique(db):
    db.add(User(email="a@area.local", password_hash="x"))
    db.commit()
    db.add(User(email="a@area.local", password_hash="y"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_one_subscription_per_service(db):
    user = User(email="a@area.local", password_hash="x")
    db.add(user)
    db.flush()
    db.add(Subscription(user_id=user.id, service="google", access_token="t1"))
    db.commit()
    db.add(Subscription(user_id=user.id, service="google", access_token="t2"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_seed_can_run_twice(db):
    seed(db)
    seed(db)
    assert db.scalar(select(func.count()).select_from(User)) == 2
    assert db.scalar(select(func.count()).select_from(Subscription)) == 1
    demo = db.scalar(select(User).where(User.email == "demo@area.local"))
    assert demo.is_confirmed


def test_get_session_gives_a_working_session(db):
    session = next(get_session())
    assert session.scalar(select(func.count()).select_from(User)) == 0
    session.close()
