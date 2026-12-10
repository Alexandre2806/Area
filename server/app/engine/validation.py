import re
from typing import Any, Literal

from app.connectors import registry
from app.connectors.base import Action, Reaction
from app.db.models import WorkflowNode
from app.engine.executor import CONDITION_OPERATORS, VALUE_REFERENCE, reference_name

WorkflowErrorCode = Literal[
    "missing_trigger",
    "extra_trigger",
    "extra_condition",
    "unexpected_branch",
    "missing_branch",
    "missing_reaction",
    "unknown_action",
    "unknown_reaction",
    "invalid_parameter",
    "invalid_condition",
    "unknown_value",
]


def make_error(position: int | None, code: WorkflowErrorCode, value: str | None = None) -> dict:
    return {"node": position, "code": code, "value": value}


def shape_errors(nodes: list[WorkflowNode]) -> list[dict]:
    errors = []
    if not nodes or nodes[0].kind != "trigger":
        errors.append(make_error(None, "missing_trigger"))
    conditions = [node for node in nodes if node.kind == "condition"]
    condition = conditions[0] if conditions else None
    for node in nodes:
        after_condition = condition is not None and node.position > condition.position
        if node.kind == "trigger" and node.position > 0:
            errors.append(make_error(node.position, "extra_trigger"))
        elif node.kind == "condition" and node is not condition:
            errors.append(make_error(node.position, "extra_condition"))
        elif after_condition and node.branch is None:
            errors.append(make_error(node.position, "missing_branch"))
        elif not after_condition and node.branch is not None:
            errors.append(make_error(node.position, "unexpected_branch"))
    reactions = [node for node in nodes if node.kind == "reaction"]
    if not reactions:
        errors.append(make_error(None, "missing_reaction"))
    return errors


def condition_is_valid(parameters: dict) -> bool:
    compare_to = parameters.get("compare_to")
    return (
        isinstance(parameters.get("value"), str)
        and parameters.get("operator") in CONDITION_OPERATORS
        and isinstance(compare_to, list)
        and all(isinstance(item, str) for item in compare_to)
    )


def find_in_catalogue(node: WorkflowNode) -> Action | Reaction | None:
    if node.kind == "trigger":
        return registry.get_action(node.service or "", node.name or "")
    return registry.get_reaction(node.service or "", node.name or "")


def catalogue_errors(nodes: list[WorkflowNode]) -> list[dict]:
    errors = []
    for node in nodes:
        if node.kind == "condition":
            if not condition_is_valid(node.parameters):
                errors.append(make_error(node.position, "invalid_condition"))
            continue
        action_or_reaction = find_in_catalogue(node)
        if action_or_reaction is None:
            code = "unknown_action" if node.kind == "trigger" else "unknown_reaction"
            errors.append(make_error(node.position, code, f"{node.service}.{node.name}"))
            continue
        for message in action_or_reaction.validate(node.parameters):
            errors.append(make_error(node.position, "invalid_parameter", message))
    return errors


def published_values(node: WorkflowNode) -> tuple[str, ...]:
    if node.kind == "trigger":
        action = registry.get_action(node.service or "", node.name or "")
        if action is None:
            return ()
        return action.outputs
    if node.kind == "condition":
        return ("result",)
    return ()


def runs_before(earlier_node: WorkflowNode, node: WorkflowNode) -> bool:
    if earlier_node.position >= node.position:
        return False
    return earlier_node.branch is None or earlier_node.branch == node.branch


def is_available(referenced_node: WorkflowNode | None, node: WorkflowNode, key: str) -> bool:
    if referenced_node is None:
        return False
    return runs_before(referenced_node, node) and key in published_values(referenced_node)


def find_references(value: Any) -> list[re.Match]:
    if isinstance(value, str):
        return list(VALUE_REFERENCE.finditer(value))
    if isinstance(value, dict):
        return find_references(list(value.values()))
    if isinstance(value, list):
        references = []
        for item in value:
            references.extend(find_references(item))
        return references
    return []


def value_errors(nodes: list[WorkflowNode]) -> list[dict]:
    errors = []
    earlier_nodes = {}
    for node in nodes:
        for reference in find_references(node.parameters):
            node_name, key = reference.group(1), reference.group(2)
            if not is_available(earlier_nodes.get(node_name), node, key):
                errors.append(make_error(node.position, "unknown_value", reference.group(0)))
        earlier_nodes[reference_name(node)] = node
    return errors


def find_errors(nodes: list[WorkflowNode]) -> list[dict]:
    errors = shape_errors(nodes)
    if not errors:
        errors = catalogue_errors(nodes)
    if not errors:
        errors = value_errors(nodes)
    return errors
