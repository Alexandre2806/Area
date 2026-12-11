import base64
from datetime import UTC, datetime, timedelta
from email import message_from_bytes

import httpx2
import pytest

from app.connectors import registry
from app.connectors.gmail import service as gmail
from app.db.models import Subscription, User, Workflow, WorkflowNode
from app.engine.executor import run_workflow

SENT: list[dict] = []


class FakeResponse:
    def __init__(self, status_code):
        self.status_code = status_code


@pytest.fixture(autouse=True)
def fake_gmail(monkeypatch):
    SENT.clear()
    registry.load()

    def post(url, json, headers, timeout):
        SENT.append({"url": url, "raw": json["raw"], "authorization": headers["Authorization"]})
        return FakeResponse(200)

    monkeypatch.setattr(httpx2, "post", post)


@pytest.fixture
def owner(db):
    user = User(email="owner@example.com", password_hash="unused")
    db.add(user)
    db.commit()
    return user


def connect_google(db, owner):
    expires_at = datetime.now(UTC) + timedelta(hours=1)
    db.add(Subscription(user_id=owner.id, service="google", access_token="google-token", expires_at=expires_at))
    db.commit()


def add_workflow(db, owner, parameters):
    nodes = [
        WorkflowNode(position=0, kind="trigger", service="timer", name="daily_at", parameters={"time": "09:00"}),
        WorkflowNode(position=1, kind="reaction", service="gmail", name="send_mail", parameters=parameters),
    ]
    workflow = Workflow(user_id=owner.id, name="Mail", nodes=nodes)
    db.add(workflow)
    db.commit()
    return workflow


def read_mail(raw):
    return message_from_bytes(base64.urlsafe_b64decode(raw))


MAIL = {"to": "team@example.com", "subject": "Rappel du {{ trigger.weekday }}", "body": "Il est {{ trigger.time }}."}


def test_gmail_is_in_about():
    assert [reaction.name for reaction in registry.SERVICES["gmail"].reactions] == ["send_mail"]


def test_send_mail_fills_the_values_and_uses_the_google_token(db, owner):
    connect_google(db, owner)
    workflow = add_workflow(db, owner, MAIL)

    run = run_workflow(db, workflow, {"weekday": "monday", "time": "09:00"})

    assert run.status == "succeeded"
    assert len(SENT) == 1
    assert SENT[0]["url"] == gmail.SEND_URL
    assert SENT[0]["authorization"] == "Bearer google-token"
    mail = read_mail(SENT[0]["raw"])
    assert mail["To"] == "team@example.com"
    assert mail["Subject"] == "Rappel du monday"
    assert mail.get_payload(decode=True).decode().strip() == "Il est 09:00."


def test_recipient_can_come_from_the_trigger(db, owner):
    connect_google(db, owner)
    workflow = add_workflow(db, owner, {**MAIL, "to": "{{ trigger.weekday }}@example.com"})

    run = run_workflow(db, workflow, {"weekday": "monday", "time": "09:00"})

    assert run.status == "succeeded"
    assert read_mail(SENT[0]["raw"])["To"] == "monday@example.com"


def test_without_google_account_the_run_fails(db, owner):
    workflow = add_workflow(db, owner, MAIL)

    run = run_workflow(db, workflow, {"weekday": "monday", "time": "09:00"})

    assert run.status == "failed"
    assert run.error == f"gmail.send_mail: user {owner.id} is not subscribed to google"
    assert SENT == []


def test_invalid_recipient_fails_without_sending(db, owner):
    connect_google(db, owner)
    workflow = add_workflow(db, owner, {**MAIL, "to": "not-an-email"})

    run = run_workflow(db, workflow, {"weekday": "monday", "time": "09:00"})

    assert run.status == "failed"
    assert run.error == "gmail.send_mail: invalid recipient: not-an-email"
    assert SENT == []


def test_header_injection_is_refused(db, owner):
    connect_google(db, owner)
    workflow = add_workflow(db, owner, {**MAIL, "subject": "Hello\nBcc: spy@example.com"})

    run = run_workflow(db, workflow, {"weekday": "monday", "time": "09:00"})

    assert run.status == "failed"
    assert SENT == []


def test_gmail_error_fails_the_run(db, owner, monkeypatch):
    connect_google(db, owner)
    monkeypatch.setattr(httpx2, "post", lambda url, json, headers, timeout: FakeResponse(403))
    workflow = add_workflow(db, owner, MAIL)

    run = run_workflow(db, workflow, {"weekday": "monday", "time": "09:00"})

    assert run.status == "failed"
    assert run.error == "gmail.send_mail: Gmail answered 403"


def test_missing_parameter_is_refused():
    errors = registry.get_reaction("gmail", "send_mail").validate({"to": "a@b.c", "subject": "s"})
    assert errors == ["body: required"]
