import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


@dataclass(frozen=True)
class Param:
    name: str
    type: str
    description: str
    required: bool = True


@dataclass(frozen=True)
class Context:
    user_id: int
    now: datetime


@dataclass(frozen=True)
class Event:
    id: str
    data: dict[str, str]


def check_type(value: object, kind: str) -> bool:
    if kind == "string":
        return isinstance(value, str)
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "time":
        return isinstance(value, str) and TIME_PATTERN.match(value) is not None
    raise ValueError(f"unknown param type: {kind}")


class Node(ABC):
    name: str = ""
    description: str = ""
    params: tuple[Param, ...] = ()

    def validate(self, values: dict) -> list[str]:
        errors = []
        known = {param.name for param in self.params}
        for key in values:
            if key not in known:
                errors.append(f"{key}: unknown parameter")
        for param in self.params:
            if param.name not in values:
                if param.required:
                    errors.append(f"{param.name}: required")
            elif not check_type(values[param.name], param.type):
                errors.append(f"{param.name}: must be of type {param.type}")
        return errors

    def describe(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "params": [
                {"name": p.name, "type": p.type, "description": p.description, "required": p.required}
                for p in self.params
            ],
        }


class Action(Node):
    outputs: tuple[str, ...] = ()

    @abstractmethod
    def check(self, values: dict, context: Context) -> list[Event]: ...

    def describe(self) -> dict:
        return {**super().describe(), "outputs": list(self.outputs)}


class Reaction(Node):
    @abstractmethod
    def execute(self, values: dict, context: Context) -> None: ...


@dataclass(frozen=True)
class Service:
    name: str
    description: str
    actions: tuple[Action, ...] = ()
    reactions: tuple[Reaction, ...] = ()
    oauth: str | None = None

    def describe(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "oauth": self.oauth,
            "actions": [action.describe() for action in self.actions],
            "reactions": [reaction.describe() for reaction in self.reactions],
        }
