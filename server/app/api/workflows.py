from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.current_user import get_current_user
from app.db.models import User, Workflow, WorkflowNode
from app.db.session import get_session
from app.engine.validation import WorkflowErrorCode, find_errors

router = APIRouter(tags=["workflows"], responses={401: {"description": "Not authenticated"}})

NOT_FOUND = {404: {"description": "Workflow not found"}}


class NodeInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kind: Literal["trigger", "condition", "reaction"]
    service: str | None = Field(default=None, max_length=50)
    name: str | None = Field(default=None, max_length=100)
    parameters: dict[str, Any] = {}
    branch: Literal["yes", "no"] | None = None


class WorkflowRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    nodes: list[NodeInfo]


class WorkflowResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    enabled: bool
    nodes: list[NodeInfo]
    created_at: datetime


class EnabledRequest(BaseModel):
    enabled: bool


class WorkflowError(BaseModel):
    node: int | None
    code: WorkflowErrorCode
    value: str | None


class InvalidWorkflowResponse(BaseModel):
    detail: list[WorkflowError]


INVALID_WORKFLOW = {400: {"model": InvalidWorkflowResponse, "description": "Invalid workflow"}}


def find_workflow(session: Session, workflow_id: int, user: User) -> Workflow:
    workflow = session.scalar(select(Workflow).where(Workflow.id == workflow_id, Workflow.user_id == user.id))
    if workflow is None:
        raise HTTPException(status_code=404, detail="workflow_not_found")
    return workflow


def make_nodes(nodes: list[NodeInfo]) -> list[WorkflowNode]:
    return [
        WorkflowNode(
            position=position,
            kind=node.kind,
            service=node.service,
            name=node.name,
            parameters=node.parameters,
            branch=node.branch,
        )
        for position, node in enumerate(nodes)
    ]


def check_nodes(nodes: list[WorkflowNode]) -> None:
    errors = find_errors(nodes)
    if errors:
        raise HTTPException(status_code=400, detail=errors)


@router.post("/workflows", status_code=201, responses=INVALID_WORKFLOW)
def create_workflow(
    body: WorkflowRequest,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> WorkflowResponse:
    nodes = make_nodes(body.nodes)
    check_nodes(nodes)
    workflow = Workflow(user_id=user.id, name=body.name, nodes=nodes)
    session.add(workflow)
    session.commit()
    return WorkflowResponse.model_validate(workflow)


@router.get("/workflows")
def list_workflows(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[WorkflowResponse]:
    workflows = session.scalars(select(Workflow).where(Workflow.user_id == user.id).order_by(Workflow.id))
    return [WorkflowResponse.model_validate(workflow) for workflow in workflows]


@router.get("/workflows/{workflow_id}", responses=NOT_FOUND)
def read_workflow(
    workflow_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> WorkflowResponse:
    workflow = find_workflow(session, workflow_id, user)
    return WorkflowResponse.model_validate(workflow)


@router.put("/workflows/{workflow_id}", responses=NOT_FOUND | INVALID_WORKFLOW)
def update_workflow(
    workflow_id: int,
    body: WorkflowRequest,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> WorkflowResponse:
    workflow = find_workflow(session, workflow_id, user)
    nodes = make_nodes(body.nodes)
    check_nodes(nodes)
    workflow.name = body.name
    workflow.nodes = nodes
    session.commit()
    return WorkflowResponse.model_validate(workflow)


@router.delete("/workflows/{workflow_id}", status_code=204, responses=NOT_FOUND)
def delete_workflow(
    workflow_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> None:
    workflow = find_workflow(session, workflow_id, user)
    session.delete(workflow)
    session.commit()


@router.patch("/workflows/{workflow_id}/enabled", responses=NOT_FOUND)
def set_workflow_enabled(
    workflow_id: int,
    body: EnabledRequest,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> WorkflowResponse:
    workflow = find_workflow(session, workflow_id, user)
    workflow.enabled = body.enabled
    session.commit()
    return WorkflowResponse.model_validate(workflow)
