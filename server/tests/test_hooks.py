from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import func, select

from app import settings
from app.connectors import registry
from app.connectors.base import Action, Param, Reaction, Service
from app.db.models import SeenEvent, User, Workflow, WorkflowNode, WorkflowRun
from app.hooks import scheduler

PARIS = ZoneInfo("Europe/Paris")
RECEIVED: list[str] = []


class Record(Reaction):
    name = "record"
    description = "Garde le message"
    params = (Param("message", "string", "Message"),)

    def execute(self, values, context):
        RECEIVED.append(values["message"])


class Broken(Action):
    name = "broken"
    description = "Plante à chaque passage"

    def check(self, values, context):
        raise RuntimeError("service down")


@pytest.fixture(autouse=True)
def hook_service():
    registry.load()
    registry.register(Service(name="hooktest", description="Test", actions=(Broken(),), reactions=(Record(),)))
    RECEIVED.clear()
    yield
    del registry.SERVICES["hooktest"]


@pytest.fixture
def owner(db):
    user = User(email="owner@example.com", password_hash="unused")
    db.add(user)
    db.commit()
    return user


def add_workflow(db, owner, trigger, enabled=True):
    nodes = [
        WorkflowNode(position=0, kind="trigger", **trigger),
        WorkflowNode(
            position=1,
            kind="reaction",
            service="hooktest",
            name="record",
            parameters={"message": "{{ trigger.weekday }} {{ trigger.time }}"},
        ),
    ]
    workflow = Workflow(user_id=owner.id, name="Test", enabled=enabled, nodes=nodes)
    db.add(workflow)
    db.commit()
    return workflow


def daily_at(time):
    return {"service": "timer", "name": "daily_at", "parameters": {"time": time}}


def at(text):
    return datetime.fromisoformat(text).replace(tzinfo=PARIS)


def test_timer_triggers_the_workflow_once_per_minute(db, owner):
    add_workflow(db, owner, daily_at("09:00"))
    assert scheduler.poll_once(at("2026-12-07T08:59:50")) == 0
    assert scheduler.poll_once(at("2026-12-07T09:00:05")) == 1
    assert scheduler.poll_once(at("2026-12-07T09:00:25")) == 0
    assert scheduler.poll_once(at("2026-12-07T09:00:45")) == 0
    assert RECEIVED == ["monday 09:00"]
    assert db.scalar(select(func.count()).select_from(WorkflowRun)) == 1


def test_seen_event_survives_a_restart(db, owner):
    workflow = add_workflow(db, owner, daily_at("09:00"))
    db.add(SeenEvent(hook_id=f"workflow:{workflow.id}", event_id="2026-12-07T09:00"))
    db.commit()
    assert scheduler.poll_once(at("2026-12-07T09:00:30")) == 0
    assert RECEIVED == []


def test_next_day_triggers_again(db, owner):
    add_workflow(db, owner, daily_at("09:00"))
    scheduler.poll_once(at("2026-12-07T09:00:05"))
    scheduler.poll_once(at("2026-12-08T09:00:05"))
    assert RECEIVED == ["monday 09:00", "tuesday 09:00"]


def test_each_workflow_has_its_own_events(db, owner):
    add_workflow(db, owner, daily_at("09:00"))
    add_workflow(db, owner, daily_at("09:00"))
    assert scheduler.poll_once(at("2026-12-07T09:00:05")) == 2


def test_disabled_workflow_is_ignored(db, owner):
    add_workflow(db, owner, daily_at("09:00"), enabled=False)
    assert scheduler.poll_once(at("2026-12-07T09:00:05")) == 0


def test_bad_triggers_do_not_stop_the_others(db, owner):
    add_workflow(db, owner, {"service": "hooktest", "name": "broken", "parameters": {}})
    add_workflow(db, owner, {"service": "missing", "name": "nothing", "parameters": {}})
    add_workflow(db, owner, daily_at("9h"))
    add_workflow(db, owner, daily_at("09:00"))
    assert scheduler.poll_once(at("2026-12-07T09:00:05")) == 1
    assert RECEIVED == ["monday 09:00"]


def test_interval_trigger(db, owner):
    add_workflow(db, owner, {"service": "timer", "name": "every_n_minutes", "parameters": {"minutes": 15}})
    for minute in range(0, 60):
        scheduler.poll_once(at(f"2026-12-07T10:{minute:02d}:10"))
    assert RECEIVED == ["monday 10:00", "monday 10:15", "monday 10:30", "monday 10:45"]


def test_scheduler_thread_starts_and_stops(db, owner, monkeypatch):
    monkeypatch.setattr(settings, "HOOKS_POLL_SECONDS", 0)
    thread = scheduler.start()
    assert thread.is_alive()
    scheduler.stop()
    thread.join(timeout=2)
    assert not thread.is_alive()
