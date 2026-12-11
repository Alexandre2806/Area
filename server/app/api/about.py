import time

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.connectors.registry import SERVICES

router = APIRouter()


class ParamInfo(BaseModel):
    name: str
    type: str
    description: str
    required: bool


class ReactionInfo(BaseModel):
    name: str
    description: str
    params: list[ParamInfo]


class ActionInfo(ReactionInfo):
    outputs: list[str]


class ServiceInfo(BaseModel):
    name: str
    description: str
    oauth: str | None
    actions: list[ActionInfo]
    reactions: list[ReactionInfo]


class ClientInfo(BaseModel):
    host: str


class ServerInfo(BaseModel):
    current_time: int
    services: list[ServiceInfo]


class AboutResponse(BaseModel):
    client: ClientInfo
    server: ServerInfo


@router.get("/about.json")
def about(request: Request) -> AboutResponse:
    return AboutResponse(
        client=ClientInfo(host=request.client.host if request.client else ""),
        server=ServerInfo(
            current_time=int(time.time()),
            services=[ServiceInfo(**service.describe()) for service in SERVICES.values()],
        ),
    )
