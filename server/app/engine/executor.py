import re
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.connectors import registry
from app.connectors.base import Context
from app.db.models import Workflow, WorkflowNode, WorkflowRun

VALUE_REFERENCE = re.compile(r"\{\{\s*(\w+)\.(\w+)\s*\}\}")
CONDITION_OPERATORS = ("is_one_of", "is_not_one_of")


class NodeFailed(Exception):
    pass


def reference_name(node: WorkflowNode) -> str:
    if node.kind == "trigger":
        return "trigger"
    return f"node_{node.position}"


def fill_in(value: Any, node_values: dict[str, dict]) -> Any:
    if isinstance(value, dict):
        return {key: fill_in(item, node_values) for key, item in value.items()}
    if isinstance(value, list):
        return [fill_in(item, node_values) for item in value]
    if not isinstance(value, str):
        return value

    def replace(reference: re.Match) -> str:
        node_name, key = reference.group(1), reference.group(2)
        if key not in node_values.get(node_name, {}):
            raise NodeFailed(f"unknown value: {{{{ {node_name}.{key} }}}}")
        return str(node_values[node_name][key])

    return VALUE_REFERENCE.sub(replace, value)


def condition_is_true(parameters: dict) -> bool:
    operator = parameters.get("operator")
    compare_to = parameters.get("compare_to")
    if not isinstance(compare_to, list):
        raise NodeFailed("condition: compare_to must be a list")
    if operator == "is_one_of":
        return parameters.get("value") in compare_to
    if operator == "is_not_one_of":
        return parameters.get("value") not in compare_to
    raise NodeFailed(f"condition: unknown operator {operator}")


def run_reaction(node: WorkflowNode, parameters: dict, context: Context) -> None:
    reaction = registry.get_reaction(node.service or "", node.name or "")
    if reaction is None:
        raise NodeFailed(f"unknown reaction: {node.service}.{node.name}")
    errors = reaction.validate(parameters)
    if errors:
        raise NodeFailed(f"{node.service}.{node.name}: " + ", ".join(errors))
    try:
        reaction.execute(parameters, context)
    except Exception as error:
        raise NodeFailed(f"{node.service}.{node.name}: {error}") from error


def run_workflow(session: Session, workflow: Workflow, trigger_values: dict[str, str]) -> WorkflowRun:
    run = WorkflowRun(
        workflow_id=workflow.id,
        status="running",
        node_values={"trigger": trigger_values},
        started_at=datetime.now(timezone.utc),
    )
    session.add(run)
    session.commit()

    context = Context(user_id=workflow.user_id, now=run.started_at)
    node_values: dict[str, dict] = {"trigger": dict(trigger_values)}
    chosen_branch = None
    try:
        for node in workflow.nodes[1:]:
            if node.branch is not None and node.branch != chosen_branch:
                continue
            parameters = fill_in(node.parameters, node_values)
            if node.kind == "condition":
                chosen_branch = "yes" if condition_is_true(parameters) else "no"
                node_values[reference_name(node)] = {"result": chosen_branch}
            else:
                run_reaction(node, parameters, context)
                node_values[reference_name(node)] = {}
        run.status = "succeeded"
    except NodeFailed as error:
        run.status = "failed"
        run.error = str(error)

    run.node_values = node_values
    run.finished_at = datetime.now(timezone.utc)
    session.commit()
    return run
