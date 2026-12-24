"""REST API for standards-aligned AI SSDLC workflow execution."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.agent.executors import get_executor_registry
from app.core.deps import require_roles
from app.models.ai_ssdlc import (
    ExecutorDescriptor,
    RunHistory,
    WorkflowProfile,
    WorkflowRun,
)
from app.services.ai_ssdlc_workflow import (
    WorkflowRunNotFoundError,
    WorkflowRunStateError,
    ai_ssdlc_workflow_service,
)
from app.services.workflow_profiles import get_workflow_profile_registry

router = APIRouter(prefix="/ai-ssdlc", tags=["ai-ssdlc"])

RUN_ROLES = ("admin", "auditor", "user", "client", "security_reviewer")
REVIEW_ROLES = ("admin", "security_reviewer", "security_approver")
RUN_DEP = Depends(require_roles(*RUN_ROLES))
READ_DEP = Depends(require_roles(*RUN_ROLES, "security_approver"))
REVIEW_DEP = Depends(require_roles(*REVIEW_ROLES))


class WorkflowRunCreateRequest(BaseModel):
    profile_id: str = "assurance-loop"
    workspace: str = "."
    preferred_executors: list[str] = Field(default_factory=list, max_length=10)


class WorkflowReviewRequest(BaseModel):
    action: Literal["approve", "reject"]
    comment: str | None = Field(default=None, max_length=4000)


@router.get("/profiles", response_model=list[WorkflowProfile])
async def list_workflow_profiles(current_user: Any = READ_DEP):
    del current_user
    return get_workflow_profile_registry().list()


@router.get("/executors", response_model=list[ExecutorDescriptor])
async def list_agent_executors(current_user: Any = READ_DEP):
    del current_user
    return get_executor_registry().descriptors()


@router.post("/runs", response_model=WorkflowRun, status_code=202)
async def create_workflow_run(
    body: WorkflowRunCreateRequest,
    current_user: Any = RUN_DEP,
):
    try:
        return await ai_ssdlc_workflow_service.create_run(
            profile_id=body.profile_id,
            workspace=body.workspace,
            tenant_id=current_user.tenant_id,
            created_by_id=current_user.id,
            preferred_executors=tuple(body.preferred_executors),
        )
    except KeyError as exc:
        raise HTTPException(404, "Workflow profile not found") from exc
    except (ValueError, WorkflowRunStateError) as exc:
        raise HTTPException(400, str(exc)) from exc


@router.get("/runs", response_model=list[WorkflowRun])
async def list_workflow_runs(current_user: Any = READ_DEP):
    return ai_ssdlc_workflow_service.list(tenant_id=current_user.tenant_id)


@router.get("/history", response_model=RunHistory)
def workflow_history(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: Any = READ_DEP,
):
    return ai_ssdlc_workflow_service.history(
        tenant_id=current_user.tenant_id, offset=offset, limit=limit
    )


@router.get("/runs/{run_id}", response_model=WorkflowRun)
async def get_workflow_run(run_id: str, current_user: Any = READ_DEP):
    try:
        return ai_ssdlc_workflow_service.get(
            run_id,
            tenant_id=current_user.tenant_id,
        )
    except WorkflowRunNotFoundError as exc:
        raise HTTPException(404, "Workflow run not found") from exc


@router.post("/runs/{run_id}/review", response_model=WorkflowRun)
async def review_workflow_run(
    run_id: str,
    body: WorkflowReviewRequest,
    current_user: Any = REVIEW_DEP,
):
    if current_user.id is None:
        raise HTTPException(403, "A signed-in reviewer is required")
    try:
        return ai_ssdlc_workflow_service.review(
            run_id,
            action=body.action,
            actor_id=current_user.id,
            actor_name=current_user.username,
            tenant_id=current_user.tenant_id,
            comment=body.comment,
        )
    except WorkflowRunNotFoundError as exc:
        raise HTTPException(404, "Workflow run not found") from exc
    except (ValueError, WorkflowRunStateError) as exc:
        raise HTTPException(400, str(exc)) from exc


@router.post("/runs/{run_id}/cancel", response_model=WorkflowRun)
async def cancel_workflow_run(run_id: str, current_user: Any = RUN_DEP):
    try:
        return ai_ssdlc_workflow_service.cancel(
            run_id,
            tenant_id=current_user.tenant_id,
        )
    except WorkflowRunNotFoundError as exc:
        raise HTTPException(404, "Workflow run not found") from exc
    except WorkflowRunStateError as exc:
        raise HTTPException(400, str(exc)) from exc
