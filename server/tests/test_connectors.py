import pytest

from app.connectors import registry
from app.connectors.base import Action, Param, Reaction, Service


class Echo(Reaction):
    name = "echo"
    description = "Test"
    params = (Param("text", "string", "Texte"), Param("count", "integer", "Nombre", required=False))

    def execute(self, values, context):
        return None


def test_validate_accepts_good_values():
    assert Echo().validate({"text": "hi", "count": 2}) == []
    assert Echo().validate({"text": "hi"}) == []


def test_validate_lists_every_error():
    errors = Echo().validate({"count": "2", "other": 1})
    assert errors == ["other: unknown parameter", "text: required", "count: must be of type integer"]


def test_boolean_is_not_an_integer():
    assert Echo().validate({"text": "hi", "count": True}) == ["count: must be of type integer"]


def test_action_without_check_cannot_be_created():
    class Broken(Action):
        name = "broken"

    with pytest.raises(TypeError):
        Broken()


def test_register_refuses_duplicate_name():
    registry.register(Service(name="test_duplicate", description="un"))
    with pytest.raises(ValueError):
        registry.register(Service(name="test_duplicate", description="deux"))
    del registry.SERVICES["test_duplicate"]
