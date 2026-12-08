from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from app.connectors import registry
from app.connectors.base import Context
from app.main import app

PARIS = ZoneInfo("Europe/Paris")


def context_at(text: str) -> Context:
    return Context(user_id=1, now=datetime.fromisoformat(text).replace(tzinfo=PARIS))


def test_registry_loads_timer_once():
    registry.load()
    registry.load()
    assert registry.get_action("timer", "daily_at") is not None
    assert registry.get_action("timer", "missing") is None
    assert registry.get_action("missing", "daily_at") is None
    assert registry.get_reaction("timer", "daily_at") is None


def test_daily_at_validation():
    daily = registry.get_action("timer", "daily_at")
    assert daily.validate({"time": "09:30"}) == []
    assert daily.validate({"time": "24:00"}) == ["time: must be of type time"]
    assert daily.validate({"time": "9:30"}) == ["time: must be of type time"]


def test_daily_at_fires_only_at_its_minute():
    daily = registry.get_action("timer", "daily_at")
    assert daily.check({"time": "09:30"}, context_at("2026-12-07T09:29:59")) == []
    events = daily.check({"time": "09:30"}, context_at("2026-12-07T09:30:40"))
    assert len(events) == 1
    event = events[0]
    assert event.id == "2026-12-07T09:30"
    assert event.data == {"date": "2026-12-07", "time": "09:30", "weekday": "monday"}


def test_every_n_minutes():
    every = registry.get_action("timer", "every_n_minutes")
    assert every.validate({"minutes": 0}) == ["minutes: must be between 1 and 1440"]
    assert every.validate({"minutes": "5"}) == ["minutes: must be of type integer"]
    assert every.check({"minutes": 5}, context_at("2026-12-07T09:03:00")) == []
    events = every.check({"minutes": 5}, context_at("2026-12-07T09:05:10"))
    assert len(events) == 1
    event = events[0]
    assert event.id == "2026-12-07T09:05"


def test_timer_is_in_about_json():
    services = TestClient(app).get("/about.json").json()["server"]["services"]
    names = [service["name"] for service in services]
    assert "timer" in names
    timer = services[names.index("timer")]
    assert timer["actions"][1]["name"] == "daily_at"
    assert timer["actions"][1]["outputs"] == ["date", "time", "weekday"]
    assert timer["actions"][1]["params"][0]["name"] == "time"
