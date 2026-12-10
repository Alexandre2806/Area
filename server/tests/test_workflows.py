import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, inspect, select

from app.auth.current_user import get_current_user
from app.connectors import registry
from app.connectors.base import Param, Reaction, Service
from app.db.models import User, WorkflowNode, WorkflowRun
from app.db.session import engine
from app.engine.validation import runs_before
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
MESSAGE_WITHOUT_BRANCH = {**DISCORD_MESSAGE, "branch": None}


class SendMessage(Reaction):
    name = "send_message"
    description = "Faux message Discord"
    params = (Param("message", "string", "Message"),)

    def execute(self, values, context):
        pass


class SendEmail(Reaction):
    name = "send_email"
    description = "Faux mail"
    params = (Param("to", "string", "Destinataire"), Param("subject", "string", "Sujet"))

    def execute(self, values, context):
        pass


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


def errors_when_saving(client: TestClient, nodes: list[dict]) -> list[dict]:
    response = client.post("/workflows", json={"name": "Workflow cassé", "nodes": nodes})
    assert response.status_code == 400
    return response.json()["detail"]


def message(text: str, branch: str | None = None) -> dict:
    return {**DISCORD_MESSAGE, "parameters": {"message": text}, "branch": branch}


def condition_with(**parameters) -> dict:
    return {**CONDITION, "parameters": {**CONDITION["parameters"], **parameters}}


@pytest.fixture(autouse=True)
def fake_services(monkeypatch):
    discord = Service(name="discord", description="Faux Discord", reactions=(SendMessage(),))
    google = Service(name="google", description="Faux Google", reactions=(SendEmail(),))
    monkeypatch.setitem(registry.SERVICES, "discord", discord)
    monkeypatch.setitem(registry.SERVICES, "google", google)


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


@pytest.mark.parametrize(
    ("nodes", "expected_error"),
    [
        ([MESSAGE_WITHOUT_BRANCH], {"node": None, "code": "missing_trigger", "value": None}),
        ([TRIGGER, TRIGGER, MESSAGE_WITHOUT_BRANCH], {"node": 1, "code": "extra_trigger", "value": None}),
        ([TRIGGER, CONDITION, CONDITION, DISCORD_MESSAGE], {"node": 2, "code": "extra_condition", "value": None}),
        ([TRIGGER, DISCORD_MESSAGE], {"node": 1, "code": "unexpected_branch", "value": None}),
        ([TRIGGER, CONDITION, MESSAGE_WITHOUT_BRANCH], {"node": 2, "code": "missing_branch", "value": None}),
        ([TRIGGER, CONDITION], {"node": None, "code": "missing_reaction", "value": None}),
    ],
)
def test_workflow_with_a_wrong_shape_is_refused(client, owner, nodes, expected_error):
    log_in_as(owner)
    assert errors_when_saving(client, nodes) == [expected_error]


@pytest.mark.parametrize(
    ("nodes", "expected_error"),
    [
        (
            [{**TRIGGER, "name": "daily_att"}, MESSAGE_WITHOUT_BRANCH],
            {"node": 0, "code": "unknown_action", "value": "timer.daily_att"},
        ),
        (
            [TRIGGER, {**MESSAGE_WITHOUT_BRANCH, "name": "send_mesage"}],
            {"node": 1, "code": "unknown_reaction", "value": "discord.send_mesage"},
        ),
        (
            [{**TRIGGER, "parameters": {"time": "25:00"}}, MESSAGE_WITHOUT_BRANCH],
            {"node": 0, "code": "invalid_parameter", "value": "time: must be of type time"},
        ),
        (
            [TRIGGER, {**MESSAGE_WITHOUT_BRANCH, "parameters": {}}],
            {"node": 1, "code": "invalid_parameter", "value": "message: required"},
        ),
        (
            [TRIGGER, condition_with(operator="is_bigger_than"), DISCORD_MESSAGE],
            {"node": 1, "code": "invalid_condition", "value": None},
        ),
        (
            [TRIGGER, condition_with(compare_to="saturday"), DISCORD_MESSAGE],
            {"node": 1, "code": "invalid_condition", "value": None},
        ),
        (
            [TRIGGER, condition_with(value=3), DISCORD_MESSAGE],
            {"node": 1, "code": "invalid_condition", "value": None},
        ),
    ],
)
def test_workflow_that_does_not_match_the_catalogue_is_refused(client, owner, nodes, expected_error):
    log_in_as(owner)
    assert errors_when_saving(client, nodes) == [expected_error]


def test_all_the_errors_come_back_together(client, owner):
    log_in_as(owner)
    nodes = [TRIGGER, {**MESSAGE_WITHOUT_BRANCH, "name": "send_mesage"}, {**EMAIL, "branch": None, "parameters": {}}]
    assert errors_when_saving(client, nodes) == [
        {"node": 1, "code": "unknown_reaction", "value": "discord.send_mesage"},
        {"node": 2, "code": "invalid_parameter", "value": "to: required"},
        {"node": 2, "code": "invalid_parameter", "value": "subject: required"},
    ]


def test_catalogue_is_checked_only_once_the_shape_is_right(client, owner):
    log_in_as(owner)
    nodes = [TRIGGER, {**DISCORD_MESSAGE, "name": "send_mesage"}]
    assert errors_when_saving(client, nodes) == [{"node": 1, "code": "unexpected_branch", "value": None}]


@pytest.mark.parametrize(
    ("nodes", "expected_error"),
    [
        (
            [TRIGGER, CONDITION, message("Bonjour {{ trigger.wekday }}", "yes")],
            {"node": 2, "code": "unknown_value", "value": "{{ trigger.wekday }}"},
        ),
        (
            [TRIGGER, message("{{ node_2.result }}"), CONDITION, message("Semaine", "yes")],
            {"node": 1, "code": "unknown_value", "value": "{{ node_2.result }}"},
        ),
        (
            [TRIGGER, message("Bonjour"), message("{{ node_1.message }}")],
            {"node": 2, "code": "unknown_value", "value": "{{ node_1.message }}"},
        ),
        (
            [TRIGGER, condition_with(compare_to=["{{ trigger.wekday }}"]), message("Semaine", "yes")],
            {"node": 1, "code": "unknown_value", "value": "{{ trigger.wekday }}"},
        ),
    ],
)
def test_value_that_no_earlier_node_publishes_is_refused(client, owner, nodes, expected_error):
    log_in_as(owner)
    assert errors_when_saving(client, nodes) == [expected_error]


def test_condition_result_can_be_used_in_its_branches(client, owner):
    log_in_as(owner)
    nodes = [TRIGGER, CONDITION, message("Branche choisie : {{ node_1.result }}", "yes")]
    response = client.post("/workflows", json={"name": "Résultat de la condition", "nodes": nodes})
    assert response.status_code == 201


def test_a_node_only_sees_the_nodes_that_run_before_it():
    nodes = [TRIGGER, CONDITION, message("Semaine", "yes"), message("Week-end", "no")]
    trigger, condition, weekday_message, weekend_message = [
        WorkflowNode(position=position, **node) for position, node in enumerate(nodes)
    ]
    assert runs_before(trigger, weekend_message)
    assert runs_before(condition, weekend_message)
    assert not runs_before(weekday_message, weekend_message)
    assert not runs_before(weekend_message, condition)


def test_update_with_a_broken_workflow_is_refused_and_keeps_the_old_one(client, owner):
    log_in_as(owner)
    created = post_weekday_reminder(client)

    response = client.put(f"/workflows/{created['id']}", json={"name": "Cassé", "nodes": [TRIGGER, CONDITION]})
    assert response.status_code == 400
    assert response.json() == {"detail": [{"node": None, "code": "missing_reaction", "value": None}]}
    assert client.get(f"/workflows/{created['id']}").json() == created


def test_another_user_gets_404_even_with_a_broken_workflow(client, owner, other_user):
    log_in_as(owner)
    workflow_id = post_weekday_reminder(client)["id"]

    log_in_as(other_user)
    response = client.put(f"/workflows/{workflow_id}", json={"name": "Cassé", "nodes": [TRIGGER, CONDITION]})
    assert response.status_code == 404


def test_workflow_routes_are_in_openapi(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert {"/workflows", "/workflows/{workflow_id}", "/workflows/{workflow_id}/enabled"} <= set(paths)
