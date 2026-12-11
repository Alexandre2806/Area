import base64
import logging
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import settings
from app.auth.tokens import create_access_token
from app.db import encryption
from app.db.encryption import TokenDecryptionError, decrypt, encrypt
from app.db.models import Subscription, User
from app.main import app
from app.oauth import tokens
from app.oauth.providers import PROVIDERS
from app.oauth.state import create_state
from app.oauth.tokens import get_access_token, save_tokens

client = TestClient(app)
ACCESS = "ya29.secret-access-token"
REFRESH = "1//secret-refresh-token"


@pytest.fixture
def user(db):
    alice = User(email="alice@example.com", password_hash="x", is_confirmed=True)
    db.add(alice)
    db.commit()
    return alice


def connect(db, user, expires_in=3600):
    save_tokens(
        db, user.id, PROVIDERS["google"], {"access_token": ACCESS, "refresh_token": REFRESH, "expires_in": expires_in}
    )


def stored(db, column):
    return db.execute(text(f"select {column} from subscriptions")).scalar_one()


def write(db, column, value):
    db.execute(text(f"update subscriptions set {column} = :value"), {"value": value})
    db.commit()
    db.expire_all()


def flip_one_byte(value):
    data = bytearray(base64.urlsafe_b64decode(value.removeprefix("v1:")))
    data[-1] ^= 1
    return "v1:" + base64.urlsafe_b64encode(bytes(data)).decode()


def test_tokens_are_unreadable_in_the_database(db, user):
    connect(db, user)
    for column, token in (("access_token", ACCESS), ("refresh_token", REFRESH)):
        assert stored(db, column).startswith("v1:")
        assert token not in stored(db, column)
    assert get_access_token(db, user.id, "google") == ACCESS


def test_same_token_gives_a_different_ciphertext_each_time():
    assert encrypt(ACCESS) != encrypt(ACCESS)
    assert decrypt(encrypt(ACCESS)) == ACCESS


def test_token_modified_by_one_byte_is_refused(db, user):
    connect(db, user)
    write(db, "access_token", flip_one_byte(stored(db, "access_token")))
    with pytest.raises(TokenDecryptionError):
        get_access_token(db, user.id, "google")


def test_plaintext_token_written_in_the_database_is_refused(db, user):
    connect(db, user)
    write(db, "access_token", ACCESS)
    with pytest.raises(TokenDecryptionError):
        get_access_token(db, user.id, "google")


def test_token_from_another_key_is_refused(monkeypatch):
    other_key = base64.urlsafe_b64encode(b"k" * 32).decode()
    ciphertext = encrypt(ACCESS)
    monkeypatch.setattr(settings, "TOKEN_ENCRYPTION_KEY", other_key)
    with pytest.raises(TokenDecryptionError):
        decrypt(ciphertext)


@pytest.mark.parametrize("key", ["", "too-short", base64.urlsafe_b64encode(b"k" * 16).decode()])
def test_missing_or_wrong_size_key_is_refused(monkeypatch, key):
    monkeypatch.setattr(settings, "TOKEN_ENCRYPTION_KEY", key)
    with pytest.raises(RuntimeError):
        encryption.get_key()


def test_damaged_subscription_can_be_listed_deleted_and_reconnected(db, user):
    connect(db, user)
    write(db, "access_token", flip_one_byte(stored(db, "access_token")))
    headers = {"Authorization": f"Bearer {create_access_token(user.id)}"}

    assert [item["service"] for item in client.get("/oauth/subscriptions", headers=headers).json()] == ["google"]
    connect(db, user)
    assert get_access_token(db, user.id, "google") == ACCESS
    assert client.delete("/oauth/google", headers=headers).status_code == 204
    assert db.query(Subscription).count() == 0


def test_migration_encrypts_existing_tokens_and_downgrade_restores_them(alembic_config, db, user):
    command.downgrade(alembic_config, "0002")
    db.execute(
        text(
            "insert into subscriptions (user_id, service, access_token, refresh_token, scopes)"
            " values (:u, 'google', :a, :r, '')"
        ),
        {"u": user.id, "a": ACCESS, "r": REFRESH},
    )
    db.commit()

    command.upgrade(alembic_config, "0003")
    assert stored(db, "access_token").startswith("v1:")
    assert get_access_token(db, user.id, "google") == ACCESS

    command.downgrade(alembic_config, "0002")
    assert stored(db, "access_token") == ACCESS
    assert stored(db, "refresh_token") == REFRESH
    command.upgrade(alembic_config, "head")


def test_tokens_never_appear_in_the_logs(db, user, monkeypatch, caplog):
    def fake_request_tokens(provider, data):
        return {"access_token": ACCESS, "refresh_token": REFRESH, "expires_in": 1}

    monkeypatch.setattr(tokens, "request_tokens", fake_request_tokens)
    caplog.set_level(logging.DEBUG)

    client.get("/oauth/google/callback", params={"state": create_state(user.id, "google"), "code": "c"})
    get_access_token(db, user.id, "google")
    write(db, "access_token", flip_one_byte(stored(db, "access_token")))
    with pytest.raises(TokenDecryptionError) as error:
        get_access_token(db, user.id, "google")

    assert "oauth connected" in caplog.text
    for secret in (ACCESS, REFRESH):
        assert secret not in caplog.text
        assert secret not in str(error.value)


def test_expired_token_is_refreshed_and_stored_encrypted(db, user, monkeypatch):
    monkeypatch.setattr(
        tokens, "request_tokens", lambda provider, data: {"access_token": "new-access", "expires_in": 3600}
    )
    connect(db, user, expires_in=1)
    assert get_access_token(db, user.id, "google") == "new-access"
    assert "new-access" not in stored(db, "access_token")
    assert datetime.now(UTC) + timedelta(minutes=50) < db.query(Subscription).one().expires_at.replace(tzinfo=UTC)
