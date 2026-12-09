from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.workflows import NOT_FOUND, find_workflow
from app.auth.current_user import get_current_user
from app.connectors.timer.service import tick
from app.db.models import User, WorkflowRun
from app.db.session import get_session
from app.engine.executor import run_workflow

router = APIRouter(tags=["runs"], responses={401: {"description": "Not authenticated"}})


class RunRequest(BaseModel):
    trigger_values: dict[str, str] | None = None


class RunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: Literal["running", "succeeded", "failed"]
    node_values: dict[str, dict[str, Any]]
    error: str | None
    started_at: datetime
    finished_at: datetime | None


@router.get("/workflows/{workflow_id}/runs", responses=NOT_FOUND)
def list_runs(
    workflow_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[RunResponse]:
    find_workflow(session, workflow_id, user)
    runs = session.scalars(
        select(WorkflowRun).where(WorkflowRun.workflow_id == workflow_id).order_by(WorkflowRun.id.desc())
    )
    return [RunResponse.model_validate(run) for run in runs]


@router.post("/workflows/{workflow_id}/run", status_code=201, responses=NOT_FOUND)
def run_workflow_now(
    workflow_id: int,
    body: RunRequest | None = None,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> RunResponse:
    workflow = find_workflow(session, workflow_id, user)
    if body is not None and body.trigger_values is not None:
        trigger_values = body.trigger_values
    else:
        trigger_values = tick(datetime.now()).data
    run = run_workflow(session, workflow, trigger_values)
    return RunResponse.model_validate(run)
