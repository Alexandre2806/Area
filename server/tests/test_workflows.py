import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, inspect, select

from app.auth.current_user import get_current_user
from app.db.models import User, WorkflowNode, WorkflowRun
from app.db.session import engine
from app.main import app

TRIGGER = {
    "kind": "trigger",
    "service": "timer",
    "name": "daily_at",
    "parameters": {"time": "09:00"},
    "branch": None,
}
CONDITION = {
    "kind": "condition",
    "service": None,
    "name": None,
    "parameters": {"value": "{{ trigger.weekday }}", "operator": "is_not_one_of", "compare_to": ["saturday", "sunday"]},
    "branch": None,
}
DISCORD_MESSAGE = {
    "kind": "reaction",
    "service": "discord",
    "name": "send_message",
    "parameters": {"message": "Bonjour, nous sommes {{ trigger.weekday }}"},
    "branch": "yes",
}
EMAIL = {
    "kind": "reaction",
    "service": "google",
    "name": "send_email",
    "parameters": {"to": "team@area.local", "subject": "Rappel du {{ trigger.date }}"},
    "branch": "yes",
}
WEEKDAY_REMINDER = {"name": "Rappel des jours de semaine", "nodes": [TRIGGER, CONDITION, DISCORD_MESSAGE, EMAIL]}


def add_user(db, email: str) -> User:
    user = User(email=email, password_hash="unused")
    db.add(user)
    db.commit()
    return user


def log_in_as(user: User) -> None:
    app.dependency_overrides[get_current_user] = lambda: user


def post_weekday_reminder(client: TestClient) -> dict:
    response = client.post("/workflows", json=WEEKDAY_REMINDER)
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def client(db):
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def owner(db):
    return add_user(db, "owner@area.local")


@pytest.fixture
def other_user(db):
    return add_user(db, "other@area.local")


def test_migration_creates_the_workflow_tables(db):
    assert {"workflows", "nodes", "runs"} <= set(inspect(engine).get_table_names())


def test_create_gives_back_the_workflow_with_its_id(client, owner):
    log_in_as(owner)
    response = client.post("/workflows", json=WEEKDAY_REMINDER)
    assert response.status_code == 201
    workflow = response.json()
    assert isinstance(workflow["id"], int)
    assert workflow["name"] == "Rappel des jours de semaine"
    assert workflow["enabled"] is True
    assert workflow["nodes"] == [TRIGGER, CONDITION, DISCORD_MESSAGE, EMAIL]


def test_nodes_are_saved_in_their_order(client, owner, db):
    log_in_as(owner)
    workflow_id = post_weekday_reminder(client)["id"]
    nodes = db.scalars(
        select(WorkflowNode).where(WorkflowNode.workflow_id == workflow_id).order_by(WorkflowNode.position)
    )
    assert [(node.position, node.kind) for node in nodes] == [
        (0, "trigger"),
        (1, "condition"),
        (2, "reaction"),
        (3, "reaction"),
    ]


def test_list_shows_only_my_workflows(client, owner, other_user):
    log_in_as(other_user)
    post_weekday_reminder(client)
    log_in_as(owner)
    first = post_weekday_reminder(client)
    second = post_weekday_reminder(client)

    response = client.get("/workflows")
    assert response.status_code == 200
    assert [workflow["id"] for workflow in response.json()] == [first["id"], second["id"]]


def test_read_gives_back_the_same_workflow(client, owner):
    log_in_as(owner)
    created = post_weekday_reminder(client)

    response = client.get(f"/workflows/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_update_replaces_the_name_and_all_the_nodes(client, owner, db):
    log_in_as(owner)
    workflow_id = post_weekday_reminder(client)["id"]
    new_nodes = [TRIGGER, {**DISCORD_MESSAGE, "branch": None}]

    response = client.put(f"/workflows/{workflow_id}", json={"name": "Message chaque matin", "nodes": new_nodes})
    assert response.status_code == 200
    assert response.json()["name"] == "Message chaque matin"
    assert response.json()["nodes"] == new_nodes
    assert client.get(f"/workflows/{workflow_id}").json()["nodes"] == new_nodes
    assert db.scalar(select(func.count()).select_from(WorkflowNode)) == 2


def test_delete_removes_the_workflow_its_nodes_and_its_runs(client, owner, db):
    log_in_as(owner)
    workflow_id = post_weekday_reminder(client)["id"]
    db.add(WorkflowRun(workflow_id=workflow_id, status="succeeded"))
    db.commit()

    assert client.delete(f"/workflows/{workflow_id}").status_code == 204
    assert client.get(f"/workflows/{workflow_id}").status_code == 404
    assert db.scalar(select(func.count()).select_from(WorkflowNode)) == 0
    assert db.scalar(select(func.count()).select_from(WorkflowRun)) == 0


def test_disable_then_enable_a_workflow(client, owner):
    log_in_as(owner)
    workflow_id = post_weekday_reminder(client)["id"]

    response = client.patch(f"/workflows/{workflow_id}/enabled", json={"enabled": False})
    assert response.status_code == 200
    assert response.json()["enabled"] is False
    assert client.get(f"/workflows/{workflow_id}").json()["enabled"] is False

    response = client.patch(f"/workflows/{workflow_id}/enabled", json={"enabled": True})
    assert response.status_code == 200
    assert response.json()["enabled"] is True


def test_another_user_gets_404_on_my_workflow(client, owner, other_user):
    log_in_as(owner)
    workflow_id = post_weekday_reminder(client)["id"]

    log_in_as(other_user)
    assert client.get(f"/workflows/{workflow_id}").status_code == 404
    assert client.put(f"/workflows/{workflow_id}", json=WEEKDAY_REMINDER).status_code == 404
    assert client.patch(f"/workflows/{workflow_id}/enabled", json={"enabled": False}).status_code == 404
    assert client.delete(f"/workflows/{workflow_id}").status_code == 404

    log_in_as(owner)
    workflow = client.get(f"/workflows/{workflow_id}").json()
    assert workflow["name"] == "Rappel des jours de semaine"
    assert workflow["enabled"] is True


def test_unknown_workflow_gives_404(client, owner):
    log_in_as(owner)
    response = client.get("/workflows/12345")
    assert response.status_code == 404
    assert response.json() == {"detail": "workflow_not_found"}


def test_request_without_login_is_refused(client):
    assert client.get("/workflows").status_code == 401
    assert client.post("/workflows", json=WEEKDAY_REMINDER).status_code == 401


@pytest.mark.parametrize(
    "workflow",
    [
        {"name": "", "nodes": [TRIGGER]},
        {"nodes": [TRIGGER]},
        {"name": "Type de nœud inconnu", "nodes": [{"kind": "unknown"}]},
        {"name": "Branche inconnue", "nodes": [{**DISCORD_MESSAGE, "branch": "maybe"}]},
    ],
)
def test_badly_formed_workflow_is_refused(client, owner, workflow):
    log_in_as(owner)
    assert client.post("/workflows", json=workflow).status_code == 422


def test_workflow_routes_are_in_openapi(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert {"/workflows", "/workflows/{workflow_id}", "/workflows/{workflow_id}/enabled"} <= set(paths)
