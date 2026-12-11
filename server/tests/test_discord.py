import dataclasses
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import httpx2
import pytest
from fastapi.testclient import TestClient

from app import settings
from app.auth.tokens import create_access_token
from app.connectors import registry
from app.connectors.discord import service as discord
from app.db.models import Subscription, User, Workflow, WorkflowNode
from app.engine.executor import run_workflow
from app.main import app
from app.oauth import providers

CHANNEL = "111"
OTHER_CHANNEL = "222"
GUILDS = [
    {"id": "900", "owner": True, "permissions": "0"},
    {"id": "901", "owner": False, "permissions": "32"},
    {"id": "902", "owner": False, "permissions": "2048"},
]
CHANNEL_GUILDS = {CHANNEL: "900", OTHER_CHANNEL: "902", "333": "901", "444": "999"}


class FakeResponse:
    def __init__(self, status_code, body):
        self.status_code = status_code
        self.body = body

    def json(self):
        return self.body


@pytest.fixture
def discord_api(monkeypatch):
    calls = []

    def request(method, url, json, headers, timeout):
        path = url.removeprefix(discord.API_URL)
        calls.append({"method": method, "path": path, "json": json, "authorization": headers["Authorization"]})
        if path == "/users/@me/guilds":
            return FakeResponse(200, GUILDS)
        channel_id = path.split("/")[2]
        if channel_id not in CHANNEL_GUILDS:
            return FakeResponse(404, {})
        if method == "GET":
            return FakeResponse(200, {"id": channel_id, "guild_id": CHANNEL_GUILDS[channel_id]})
        return FakeResponse(200, {"id": "1"})

    registry.load()
    monkeypatch.setattr(httpx2, "request", request)
    monkeypatch.setattr(settings, "DISCORD_BOT_TOKEN", "bot-token")
    return calls


@pytest.fixture
def owner(db):
    user = User(email="owner@example.com", password_hash="unused", is_confirmed=True)
    db.add(user)
    db.commit()
    return user


def connect_discord(db, owner):
    expires_at = datetime.now(UTC) + timedelta(hours=1)
    db.add(Subscription(user_id=owner.id, service="discord", access_token="user-token", expires_at=expires_at))
    db.commit()


def run(db, owner, parameters):
    nodes = [
        WorkflowNode(position=0, kind="trigger", service="timer", name="daily_at", parameters={"time": "09:00"}),
        WorkflowNode(position=1, kind="reaction", service="discord", name="send_message", parameters=parameters),
    ]
    workflow = Workflow(user_id=owner.id, name="Discord", nodes=nodes)
    db.add(workflow)
    db.commit()
    return run_workflow(db, workflow, {"weekday": "monday", "time": "09:00"})


def posts(calls):
    return [call for call in calls if call["method"] == "POST"]


def test_authorize_url_adds_the_bot(db, owner, monkeypatch):
    configured = dataclasses.replace(providers.PROVIDERS["discord"], client_id="id", client_secret="secret")
    monkeypatch.setitem(providers.PROVIDERS, "discord", configured)
    response = TestClient(app).get(
        "/oauth/discord/authorize", headers={"Authorization": f"Bearer {create_access_token(owner.id)}"}
    )
    query = parse_qs(urlparse(response.json()["url"]).query)
    assert query["scope"] == ["identify guilds bot"]
    assert query["permissions"] == ["3072"]


def test_send_message_fills_the_values(db, owner, discord_api):
    connect_discord(db, owner)

    result = run(db, owner, {"channel_id": CHANNEL, "message": "Bonjour, il est {{ trigger.time }}"})

    assert result.status == "succeeded"
    [post] = posts(discord_api)
    assert post["path"] == f"/channels/{CHANNEL}/messages"
    assert post["authorization"] == "Bot bot-token"
    assert post["json"] == {"content": "Bonjour, il est 09:00", "allowed_mentions": {"parse": []}}


def test_user_guilds_are_read_with_the_user_token(db, owner, discord_api):
    connect_discord(db, owner)
    run(db, owner, {"channel_id": CHANNEL, "message": "Salut"})
    guild_calls = [call for call in discord_api if call["path"] == "/users/@me/guilds"]
    assert guild_calls[0]["authorization"] == "Bearer user-token"


def test_manage_server_permission_is_enough(db, owner, discord_api):
    connect_discord(db, owner)
    assert run(db, owner, {"channel_id": "333", "message": "Salut"}).status == "succeeded"


@pytest.mark.parametrize("channel_id", [OTHER_CHANNEL, "444"])
def test_channel_of_a_server_not_managed_is_refused(db, owner, discord_api, channel_id):
    connect_discord(db, owner)

    result = run(db, owner, {"channel_id": channel_id, "message": "Salut"})

    assert result.status == "failed"
    assert result.error == "discord.send_message: channel is not in a Discord server you manage"
    assert posts(discord_api) == []


def test_unknown_channel_fails(db, owner, discord_api):
    connect_discord(db, owner)
    result = run(db, owner, {"channel_id": "555", "message": "Salut"})
    assert result.error == "discord.send_message: Discord answered 404"


@pytest.mark.parametrize(
    ("parameters", "error"),
    [
        ({"channel_id": "../users/@me", "message": "Salut"}, "invalid channel id: ../users/@me"),
        ({"channel_id": CHANNEL, "message": "   "}, "message is empty"),
        ({"channel_id": CHANNEL, "message": "a" * 2001}, "message is longer than 2000 characters"),
    ],
)
def test_bad_values_fail_without_calling_discord(db, owner, discord_api, parameters, error):
    connect_discord(db, owner)

    result = run(db, owner, parameters)

    assert result.error == f"discord.send_message: {error}"
    assert discord_api == []


def test_without_discord_account_the_run_fails(db, owner, discord_api):
    result = run(db, owner, {"channel_id": CHANNEL, "message": "Salut"})
    assert result.error == f"discord.send_message: user {owner.id} is not subscribed to discord"
    assert discord_api == []


def test_without_bot_token_the_run_fails(db, owner, discord_api, monkeypatch):
    monkeypatch.setattr(settings, "DISCORD_BOT_TOKEN", "")
    connect_discord(db, owner)
    result = run(db, owner, {"channel_id": CHANNEL, "message": "Salut"})
    assert result.error == "discord.send_message: Discord bot is not configured"
    assert discord_api == []
