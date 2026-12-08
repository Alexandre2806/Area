import importlib
import pkgutil

from app import connectors
from app.connectors.base import Action, Reaction, Service

SERVICES: dict[str, Service] = {}


def register(service: Service) -> None:
    if service.name in SERVICES:
        raise ValueError(f"service already registered: {service.name}")
    SERVICES[service.name] = service


def load() -> None:
    for module in pkgutil.iter_modules(connectors.__path__):
        if module.ispkg:
            service = importlib.import_module(f"{connectors.__name__}.{module.name}.service").service
            if service.name not in SERVICES:
                register(service)


def get_action(service_name: str, action_name: str) -> Action | None:
    service = SERVICES.get(service_name)
    if service is None:
        return None
    actions = [action for action in service.actions if action.name == action_name]

    return actions[0] if actions else None


def get_reaction(service_name: str, reaction_name: str) -> Reaction | None:
    service = SERVICES.get(service_name)
    if service is None:
        return None
    reactions = [reaction for reaction in service.reactions if reaction.name == reaction_name]

    return reactions[0] if reactions else None
