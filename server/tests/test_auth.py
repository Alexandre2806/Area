import logging
import re
from datetime import timedelta

from fastapi.testclient import TestClient

from app.auth import rate_limit
from app.auth.tokens import create_access_token, create_confirm_token, create_token
from app.db.seed import seed
from app.db.users import User
from app.main import app

client = TestClient(app)


def register(email="alice@example.com", password="password123"):
    return client.post("/auth/register", json={"email": email, "password": password})


def login(email="alice@example.com", password="password123"):
    return client.post("/auth/login", json={"email": email, "password": password})


def confirm_link(message):
    return re.search(r"http://\S+/auth/confirm\?token=\S+", message.get_content()).group(0)


def register_confirmed(outbox, email="alice@example.com", password="password123"):
    register(email, password)
    token = confirm_link(outbox[-1]).split("token=")[1]
    assert client.get("/auth/confirm", params={"token": token}).status_code == 200


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_stores_a_hashed_password(db):
    response = register()
    assert response.status_code == 201
    assert response.json()["email"] == "alice@example.com"
    user = db.get(User, response.json()["id"])
    assert user.password_hash.startswith("$argon2id$")
    assert "password123" not in user.password_hash


def test_register_refuses_same_email_twice(db):
    register()
    response = register(email="ALICE@example.com")
    assert response.status_code == 409


def test_register_refuses_bad_input(db):
    assert register(email="not-an-email").status_code == 422
    assert register(password="short").status_code == 422


def test_login_returns_tokens_that_open_protected_routes(db, outbox):
    register_confirmed(outbox)
    response = login(email="Alice@example.com")
    assert response.status_code == 200
    tokens = response.json()
    assert tokens["token_type"] == "bearer"
    me = client.get("/auth/me", headers=auth_header(tokens["access_token"]))
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"


def test_login_refuses_wrong_password_and_unknown_email(db, outbox):
    register_confirmed(outbox)
    for response in (login(password="wrong-password"), login(email="nobody@example.com")):
        assert response.status_code == 401
        assert response.json() == {"detail": "invalid_credentials"}


def test_protected_route_needs_a_valid_access_token(db, outbox):
    register_confirmed(outbox)
    tokens = login().json()
    missing = client.get("/auth/me")
    assert missing.status_code == 401
    assert missing.json() == {"detail": "not_authenticated"}
    assert client.get("/auth/me", headers=auth_header("garbage")).status_code == 401
    assert client.get("/auth/me", headers=auth_header(tokens["refresh_token"])).status_code == 401
    expired = create_token(1, "access", timedelta(seconds=-1))
    assert client.get("/auth/me", headers=auth_header(expired)).status_code == 401
    tampered = tokens["access_token"][:-2] + "xx"
    assert client.get("/auth/me", headers=auth_header(tampered)).status_code == 401


def test_token_of_deleted_user_is_refused(db):
    assert client.get("/auth/me", headers=auth_header(create_access_token(999))).status_code == 401


def test_refresh_gives_new_tokens(db, outbox):
    register_confirmed(outbox)
    tokens = login().json()
    response = client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert response.status_code == 200
    me = client.get("/auth/me", headers=auth_header(response.json()["access_token"]))
    assert me.status_code == 200
    wrong_type = client.post("/auth/refresh", json={"refresh_token": tokens["access_token"]})
    assert wrong_type.status_code == 401


def test_demo_accounts(db):
    seed(db)
    assert login(email="demo@area.local", password="demo1234").status_code == 200
    assert login(email="pending@area.local", password="demo1234").status_code == 403


def test_register_sends_a_confirmation_mail(db, outbox):
    register()
    assert len(outbox) == 1
    assert outbox[0]["To"] == "alice@example.com"
    assert "/auth/confirm?token=" in confirm_link(outbox[0])


def test_unconfirmed_account_cannot_log_in(db):
    register()
    response = login()
    assert response.status_code == 403
    assert response.json() == {"detail": "email_not_confirmed"}


def test_unconfirmed_account_with_wrong_password_gets_401(db):
    register()
    assert login(password="wrong-password").status_code == 401


def test_confirm_refuses_bad_tokens(db):
    register()
    access = create_access_token(1)
    expired = create_token(1, "confirm", timedelta(seconds=-1))
    for token in ("garbage", access, expired, create_confirm_token(999)):
        assert client.get("/auth/confirm", params={"token": token}).status_code == 400
    assert login().status_code == 403


def test_resend_confirmation(db, outbox):
    register()
    response = client.post("/auth/resend-confirmation", json={"email": "alice@example.com"})
    assert response.status_code == 202
    assert len(outbox) == 2
    unknown = client.post("/auth/resend-confirmation", json={"email": "nobody@example.com"})
    assert unknown.status_code == 202
    assert unknown.json() == response.json()
    assert len(outbox) == 2


def test_failed_mail_does_not_break_registration(db, monkeypatch, caplog):
    def broken_smtp(*args, **kwargs):
        raise OSError("connection refused")

    monkeypatch.setattr("app.auth.mailer.smtplib.SMTP", broken_smtp)
    assert register().status_code == 201
    assert "not sent" in caplog.text


def test_login_is_rate_limited_then_allowed_again(db, outbox, monkeypatch):
    register_confirmed(outbox)
    clock = [1000.0]
    monkeypatch.setattr(rate_limit.time, "monotonic", lambda: clock[0])
    for attempt in range(5):
        assert login(password="wrong-password").status_code == 401
    limited = login()
    assert limited.status_code == 429
    assert 0 < int(limited.headers["Retry-After"]) <= 60
    clock[0] += 61
    assert login().status_code == 200


def test_login_limit_is_per_ip_and_per_email(db, outbox):
    register_confirmed(outbox)
    for number in range(5):
        other_ip = TestClient(app, client=(f"10.0.0.{number}", 50000))
        other_ip.post("/auth/login", json={"email": "alice@example.com", "password": "wrong-password"})
    new_ip = TestClient(app, client=("10.0.0.99", 50000))
    response = new_ip.post("/auth/login", json={"email": "alice@example.com", "password": "password123"})
    assert response.status_code == 429
    other_email = new_ip.post("/auth/login", json={"email": "bob@example.com", "password": "password123"})
    assert other_email.status_code == 401


def test_register_is_rate_limited(db):
    for number in range(5):
        assert register(email=f"user{number}@example.com").status_code == 201
    assert register(email="user9@example.com").status_code == 429


def test_attempts_are_logged_without_password(db, outbox, caplog):
    caplog.set_level(logging.INFO, logger="area.auth")
    register_confirmed(outbox, password="secret-password-42")
    login(password="wrong-secret-99")
    login(password="secret-password-42")
    assert "login failed email=alice@example.com" in caplog.text
    assert "login success email=alice@example.com" in caplog.text
    assert "secret-password-42" not in caplog.text
    assert "wrong-secret-99" not in caplog.text


def test_workflow_routes_use_the_real_login(db, outbox):
    assert client.get("/workflows").json() == {"detail": "not_authenticated"}
    register_confirmed(outbox)
    tokens = login().json()
    response = client.get("/workflows", headers=auth_header(tokens["access_token"]))
    assert response.status_code == 200
    assert response.json() == []
