from datetime import timedelta

from fastapi.testclient import TestClient

from app.auth.tokens import create_access_token, create_token
from app.db.seed import seed
from app.db.users import User
from app.main import app

client = TestClient(app)


def register(email="alice@example.com", password="password123"):
    return client.post("/auth/register", json={"email": email, "password": password})


def login(email="alice@example.com", password="password123"):
    return client.post("/auth/login", json={"email": email, "password": password})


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


def test_login_returns_tokens_that_open_protected_routes(db):
    register()
    response = login(email="Alice@example.com")
    assert response.status_code == 200
    tokens = response.json()
    assert tokens["token_type"] == "bearer"
    me = client.get("/auth/me", headers=auth_header(tokens["access_token"]))
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"


def test_login_refuses_wrong_password_and_unknown_email(db):
    register()
    for response in (login(password="wrong-password"), login(email="nobody@example.com")):
        assert response.status_code == 401
        assert response.json() == {"detail": "invalid email or password"}


def test_protected_route_needs_a_valid_access_token(db):
    register()
    tokens = login().json()
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers=auth_header("garbage")).status_code == 401
    assert client.get("/auth/me", headers=auth_header(tokens["refresh_token"])).status_code == 401
    expired = create_token(1, "access", timedelta(seconds=-1))
    assert client.get("/auth/me", headers=auth_header(expired)).status_code == 401
    tampered = tokens["access_token"][:-2] + "xx"
    assert client.get("/auth/me", headers=auth_header(tampered)).status_code == 401


def test_token_of_deleted_user_is_refused(db):
    assert client.get("/auth/me", headers=auth_header(create_access_token(999))).status_code == 401


def test_refresh_gives_new_tokens(db):
    register()
    tokens = login().json()
    response = client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert response.status_code == 200
    me = client.get("/auth/me", headers=auth_header(response.json()["access_token"]))
    assert me.status_code == 200
    wrong_type = client.post("/auth/refresh", json={"refresh_token": tokens["access_token"]})
    assert wrong_type.status_code == 401


def test_demo_account_can_log_in(db):
    seed(db)
    response = login(email="demo@area.local", password="demo1234")
    assert response.status_code == 200
