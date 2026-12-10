import pytest
from fastapi.testclient import TestClient

from app.auth.current_user import get_current_user
from app.connectors import registry
from app.connectors.base import Param, Reaction, Service
from app.db.models import User, Workflow, WorkflowNode
from app.engine.executor import CONDITION_OPERATORS, run_workflow
from app.main import app

SENT_MESSAGES: list[str] = []


class SendMessage(Reaction):
    name = "send_message"
    description = "Garde le message au lieu de l'envoyer"
    params = (Param("message", "string", "Message"),)

    def execute(self, values, context):
        SENT_MESSAGES.append(values["message"])


class AlwaysFails(Reaction):
    name = "always_fails"
    description = "Échoue à chaque fois"

    def execute(self, values, context):
        raise RuntimeError("service unavailable")


TRIGGER = {"kind": "trigger", "service": "timer", "name": "daily_at", "parameters": {"time": "09:00"}}
WEEKEND_CONDITION = {
    "kind": "condition",
    "parameters": {"value": "{{ trigger.weekday }}", "operator": "is_not_one_of", "compare_to": ["saturday", "sunday"]},
}


def message(text: str, branch: str | None = None) -> dict:
    return {
        "kind": "reaction",
        "service": "test",
        "name": "send_message",
        "parameters": {"message": text},
        "branch": branch,
    }


def add_workflow(db, owner: User, nodes: list[dict]) -> Workflow:
    workflow = Workflow(
        user_id=owner.id,
        name="Test",
        nodes=[WorkflowNode(position=position, **node) for position, node in enumerate(nodes)],
    )
    db.add(workflow)
    db.commit()
    return workflow


@pytest.fixture(autouse=True)
def test_service():
    registry.register(Service(name="test", description="Test", reactions=(SendMessage(), AlwaysFails())))
    SENT_MESSAGES.clear()
    yield
    del registry.SERVICES["test"]


@pytest.fixture
def owner(db):
    user = User(email="owner@area.local", password_hash="unused")
    db.add(user)
    db.commit()
    return user


@pytest.fixture
def client(db, owner):
    app.dependency_overrides[get_current_user] = lambda: owner
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_reactions_run_in_order_with_trigger_values(db, owner):
    workflow = add_workflow(db, owner, [TRIGGER, message("Bonjour {{ trigger.weekday }}"), message("Deuxième")])

    run = run_workflow(db, workflow, {"weekday": "monday"})

    assert run.status == "succeeded"
    assert run.error is None
    assert run.finished_at is not None
    assert SENT_MESSAGES == ["Bonjour monday", "Deuxième"]
    assert run.node_values == {"trigger": {"weekday": "monday"}, "node_1": {}, "node_2": {}}


def test_condition_true_runs_only_the_yes_branch(db, owner):
    nodes = [TRIGGER, WEEKEND_CONDITION, message("Semaine", "yes"), message("Week-end", "no")]
    workflow = add_workflow(db, owner, nodes)

    run = run_workflow(db, workflow, {"weekday": "monday"})

    assert run.status == "succeeded"
    assert SENT_MESSAGES == ["Semaine"]
    assert run.node_values["node_1"] == {"result": "yes"}


def test_condition_false_runs_only_the_no_branch(db, owner):
    nodes = [TRIGGER, WEEKEND_CONDITION, message("Semaine", "yes"), message("Week-end", "no")]
    workflow = add_workflow(db, owner, nodes)

    run = run_workflow(db, workflow, {"weekday": "sunday"})

    assert SENT_MESSAGES == ["Week-end"]
    assert run.node_values["node_1"] == {"result": "no"}


@pytest.mark.parametrize("operator", CONDITION_OPERATORS)
def test_every_operator_accepted_at_save_time_can_run(db, owner, operator):
    condition = {**WEEKEND_CONDITION, "parameters": {**WEEKEND_CONDITION["parameters"], "operator": operator}}
    workflow = add_workflow(db, owner, [TRIGGER, condition, message("Oui", "yes"), message("Non", "no")])

    run = run_workflow(db, workflow, {"weekday": "monday"})

    assert run.status == "succeeded"


def test_failing_reaction_stops_the_run(db, owner):
    failing = {"kind": "reaction", "service": "test", "name": "always_fails", "parameters": {}}
    workflow = add_workflow(db, owner, [TRIGGER, failing, message("Jamais envoyé")])

    run = run_workflow(db, workflow, {"weekday": "monday"})

    assert run.status == "failed"
    assert run.error == "test.always_fails: service unavailable"
    assert SENT_MESSAGES == []


def test_unknown_value_stops_the_run(db, owner):
    workflow = add_workflow(db, owner, [TRIGGER, message("{{ trigger.missing }}")])

    run = run_workflow(db, workflow, {"weekday": "monday"})

    assert run.status == "failed"
    assert run.error == "unknown value: {{ trigger.missing }}"


def test_value_that_looks_like_a_key_arrives_as_plain_text(client, db, owner):
    workflow = add_workflow(db, owner, [TRIGGER, message("Nous sommes {{ trigger.weekday }}")])

    trigger_values = {"weekday": "{{ trigger.date }}", "date": "2026-12-16"}
    response = client.post(f"/workflows/{workflow.id}/run", json={"trigger_values": trigger_values})

    assert response.json()["status"] == "succeeded"
    assert SENT_MESSAGES == ["Nous sommes {{ trigger.date }}"]


def test_unknown_reaction_stops_the_run(db, owner):
    unknown = {"kind": "reaction", "service": "discord", "name": "nothing", "parameters": {}}
    workflow = add_workflow(db, owner, [TRIGGER, unknown])

    run = run_workflow(db, workflow, {"weekday": "monday"})

    assert run.status == "failed"
    assert run.error == "unknown reaction: discord.nothing"


def test_run_now_then_read_the_history(client, db, owner):
    workflow = add_workflow(db, owner, [TRIGGER, message("Il est {{ trigger.time }}")])

    first = client.post(f"/workflows/{workflow.id}/run")
    second = client.post(f"/workflows/{workflow.id}/run", json={"trigger_values": {"time": "09:00"}})
    assert first.status_code == 201
    assert first.json()["status"] == "succeeded"
    assert set(first.json()["node_values"]["trigger"]) == {"date", "time", "weekday"}
    assert second.json()["node_values"]["trigger"] == {"time": "09:00"}
    assert SENT_MESSAGES[1] == "Il est 09:00"

    history = client.get(f"/workflows/{workflow.id}/runs")
    assert history.status_code == 200
    assert [run["id"] for run in history.json()] == [second.json()["id"], first.json()["id"]]


def test_runs_of_another_user_give_404(client, db):
    other_user = User(email="other@area.local", password_hash="unused")
    db.add(other_user)
    db.commit()
    workflow = add_workflow(db, other_user, [TRIGGER])

    assert client.get(f"/workflows/{workflow.id}/runs").status_code == 404
    assert client.post(f"/workflows/{workflow.id}/run").status_code == 404
