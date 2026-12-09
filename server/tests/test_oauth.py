from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient

from app.auth.tokens import create_access_token
from app.db.models import Subscription, User
from app.main import app
from app.oauth import tokens
from app.oauth.state import create_state
from app.oauth.tokens import OAuthError, get_access_token

client = TestClient(app)


@pytest.fixture
def user(db):
    alice = User(email="alice@example.com", password_hash="x", is_confirmed=True)
    db.add(alice)
    db.commit()
    return alice


@pytest.fixture
def token_server(monkeypatch):
    calls = []

    def fake_request_tokens(provider, data):
        calls.append(data)
        if data.get("code") == "bad-code":
            raise OAuthError("refused")
        return {"access_token": f"access-{len(calls)}", "refresh_token": "refresh-1", "expires_in": 3600}

    monkeypatch.setattr(tokens, "request_tokens", fake_request_tokens)
    return calls


def headers(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def authorize_state(user, service="google"):
    response = client.get(f"/oauth/{service}/authorize", headers=headers(user))
    assert response.status_code == 200
    query = parse_qs(urlparse(response.json()["url"]).query)
    return query


def test_authorize_builds_the_google_url(user):
    query = authorize_state(user)
    assert query["client_id"] == ["test-google-id"]
    assert query["redirect_uri"][0].endswith("/oauth/google/callback")
    assert query["access_type"] == ["offline"]
    assert "gmail.send" in query["scope"][0]
    assert query["state"][0]


def test_authorize_needs_login_and_known_configured_service(user):
    assert client.get("/oauth/google/authorize").status_code == 401
    assert client.get("/oauth/unknown/authorize", headers=headers(user)).json() == {"detail": "service_not_found"}
    discord = client.get("/oauth/discord/authorize", headers=headers(user))
    assert discord.status_code == 503
    assert discord.json() == {"detail": "service_not_configured"}


def test_callback_stores_tokens(user, db, token_server):
    state = authorize_state(user)["state"][0]
    response = client.get("/oauth/google/callback", params={"state": state, "code": "good-code"})
    assert response.json() == {"service": "google", "status": "connected"}
    assert token_server[0]["grant_type"] == "authorization_code"
    subscription = db.query(Subscription).filter_by(user_id=user.id, service="google").one()
    assert subscription.access_token == "access-1"
    assert subscription.refresh_token == "refresh-1"
    listed = client.get("/oauth/subscriptions", headers=headers(user)).json()
    assert [item["service"] for item in listed] == ["google"]


def test_state_cannot_be_replayed(user, token_server):
    state = authorize_state(user)["state"][0]
    assert client.get("/oauth/google/callback", params={"state": state, "code": "good-code"}).status_code == 200
    replay = client.get("/oauth/google/callback", params={"state": state, "code": "good-code"})
    assert replay.status_code == 400
    assert replay.json() == {"detail": "invalid_oauth_state"}


def test_callback_refuses_bad_states(user, token_server):
    wrong_service = create_state(user.id, "discord")
    access_token = create_access_token(user.id)
    for state in ("", "garbage", wrong_service, access_token):
        response = client.get("/oauth/google/callback", params={"state": state, "code": "good-code"})
        assert response.json() == {"detail": "invalid_oauth_state"}
    assert token_server == []


def test_callback_when_user_refuses_or_service_fails(user, token_server):
    denied = client.get("/oauth/google/callback", params={"state": create_state(user.id, "google"), "error": "x"})
    assert denied.json() == {"detail": "oauth_denied"}
    failed = client.get("/oauth/google/callback", params={"state": create_state(user.id, "google"), "code": "bad-code"})
    assert failed.status_code == 502
    assert failed.json() == {"detail": "oauth_exchange_failed"}


def test_token_is_refreshed_before_expiry(user, db, token_server):
    db.add(
        Subscription(
            user_id=user.id,
            service="google",
            access_token="old",
            refresh_token="refresh-0",
            expires_at=datetime.now(UTC) + timedelta(seconds=30),
        )
    )
    db.commit()
    assert get_access_token(db, user.id, "google") == "access-1"
    assert token_server[0] == {"grant_type": "refresh_token", "refresh_token": "refresh-0"}
    assert get_access_token(db, user.id, "google") == "access-1"
    assert len(token_server) == 1


def test_refresh_keeps_old_refresh_token_when_none_is_returned(user, db, monkeypatch):
    db.add(Subscription(user_id=user.id, service="google", access_token="old", refresh_token="keep-me"))
    db.commit()
    monkeypatch.setattr(tokens, "request_tokens", lambda provider, data: {"access_token": "new", "expires_in": 3600})
    subscription = db.query(Subscription).one()
    subscription.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db.commit()
    assert get_access_token(db, user.id, "google") == "new"
    assert db.query(Subscription).one().refresh_token == "keep-me"


def test_get_access_token_errors(user, db):
    with pytest.raises(OAuthError):
        get_access_token(db, user.id, "google")
    db.add(
        Subscription(
            user_id=user.id, service="google", access_token="old", expires_at=datetime.now(UTC) - timedelta(minutes=1)
        )
    )
    db.commit()
    with pytest.raises(OAuthError):
        get_access_token(db, user.id, "google")


def test_unsubscribe(user, db):
    db.add(Subscription(user_id=user.id, service="google", access_token="t"))
    db.commit()
    assert client.delete("/oauth/google", headers=headers(user)).status_code == 204
    assert db.query(Subscription).count() == 0
    again = client.delete("/oauth/google", headers=headers(user))
    assert again.json() == {"detail": "subscription_not_found"}


def test_request_tokens_handles_service_answers(monkeypatch):
    provider = tokens.PROVIDERS["google"]
    sent = []

    def answer_with(status_code, body):
        def fake_post(url, data, headers, timeout):
            sent.append(data)
            return tokens.httpx2.Response(status_code, content=body, request=tokens.httpx2.Request("POST", url))

        monkeypatch.setattr(tokens.httpx2, "post", fake_post)

    answer_with(200, b'{"access_token": "a", "expires_in": 10}')
    assert tokens.request_tokens(provider, {"grant_type": "x"})["access_token"] == "a"
    assert sent[0]["client_secret"] == "test-google-secret"
    for status_code, body in ((400, b'{"error": "invalid_grant"}'), (200, b"not json"), (200, b'{"error": "x"}')):
        answer_with(status_code, body)
        with pytest.raises(OAuthError):
            tokens.request_tokens(provider, {"grant_type": "x"})
