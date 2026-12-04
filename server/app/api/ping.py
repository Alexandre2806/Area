from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class PingResponse(BaseModel):
    status: str


@router.get("/ping")
def ping() -> PingResponse:
    return PingResponse(status="ok")
