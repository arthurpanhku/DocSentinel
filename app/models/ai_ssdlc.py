"""Contracts for standards-aligned, provider-neutral AI SSDLC workflows."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import JSON, Column, Index
from sqlmodel import Field as SQLField
from sqlmodel import SQLModel

from app.models.evidence import EvidenceEnvelope, GateDecision


class _ImmutableModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class StandardReference(_ImmutableModel):
    framework: str
    version: str
    controls: tuple[str, ...] = ()
    url: str | None = None


class WorkflowStageDefinition(_ImmutableModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9-]*$")
    name: str
    objective: str
    evidence_kind: Literal["document"]
    required_capabilities: tuple[str, ...] = ()
    allowed_tools: tuple[str, ...] = ()
    success_criteria: tuple[str, ...] = Field(min_length=1)
    standards: tuple[StandardReference, ...] = Field(min_length=1)


class WorkflowGatePolicy(_ImmutableModel):
    version: str
    required_evidence_kinds: tuple[str, ...] = ()
    blocking_severities: tuple[Literal["critical", "high", "medium", "low"], ...] = (
        "critical",
        "high",
    )
    require_human_approval: bool = True


class WorkflowProfile(_ImmutableModel):
    schema_version: Literal["1.0"] = "1.0"
    id: str
    version: str
    name: str
    description: str
    stages: tuple[WorkflowStageDefinition, ...] = Field(min_length=1)
    gate_policy: WorkflowGatePolicy


class StageFinding(_ImmutableModel):
    id: str
    control_id: str
    severity: Literal["critical", "high", "medium", "low", "info"]
    title: str
    description: str
    evidence_refs: tuple[str, ...] = ()
    recommendation: str | None = None


class StageArtifact(_ImmutableModel):
    schema_version: Literal["1.0"] = "1.0"
    stage_id: str
    summary: str = Field(min_length=1)
    conclusion: Literal["pass", "conditional", "block", "unknown"]
    findings: tuple[StageFinding, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    standard_refs: tuple[str, ...] = ()
    recommended_actions: tuple[str, ...] = ()


class AgentExecutionRequest(_ImmutableModel):
    execution_id: UUID = Field(default_factory=uuid4)
    workflow_run_id: UUID
    stage: WorkflowStageDefinition
    workspace: str
    prompt: str
    previous_artifacts: tuple[StageArtifact, ...] = ()
    timeout_seconds: int = Field(default=900, ge=1, le=7200)
    max_output_bytes: int = Field(default=2_000_000, ge=1024)
    mode: Literal["read_only"] = "read_only"


class AgentExecutionResult(_ImmutableModel):
    execution_id: UUID
    executor_id: str
    status: Literal["succeeded", "failed", "timed_out"]
    started_at: datetime
    completed_at: datetime
    artifact: StageArtifact | None = None
    error: str | None = None
    trace: dict[str, Any] = Field(default_factory=dict)


class ExecutorDescriptor(_ImmutableModel):
    id: str
    kind: Literal["local_cli", "api"]
    available: bool
    version: str | None = None
    capabilities: tuple[str, ...] = ()
    reason: str | None = None


class WorkflowStageRun(BaseModel):
    model_config = ConfigDict(extra="forbid")

    stage_id: str
    status: Literal["pending", "running", "completed", "failed"] = "pending"
    executor_id: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    artifact: StageArtifact | None = None
    execution_error: str | None = None
    evidence_id: UUID | None = None


class WorkflowApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["approve", "reject"]
    actor_id: int
    actor_name: str
    comment: str | None = None
    decided_at: datetime


class WorkflowRun(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    run_id: UUID = Field(default_factory=uuid4)
    tenant_id: str = "default"
    created_by_id: int | None = None
    profile_id: str
    profile_version: str
    workspace: str
    status: Literal[
        "pending",
        "running",
        "review_pending",
        "approved",
        "rejected",
        "blocked",
        "failed",
        "cancelled",
    ] = "pending"
    preferred_executors: tuple[str, ...] = ()
    stages: list[WorkflowStageRun] = Field(default_factory=list)
    evidence: list[EvidenceEnvelope] = Field(default_factory=list)
    gate_decision: GateDecision | None = None
    approval: WorkflowApproval | None = None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None


class RunSummary(BaseModel):
    run_id: UUID
    profile_id: str
    workspace: str
    status: str
    created_at: datetime


class RunHistory(BaseModel):
    items: list[RunSummary]
    has_more: bool


class WorkflowRunRecord(SQLModel, table=True):
    """Durable JSON record for an AI SSDLC workflow run."""

    __tablename__ = "ai_ssdlc_workflow_runs"
    __table_args__ = (
        Index("ix_workflow_tenant_history", "tenant_id", "created_at", "run_id"),
    )

    run_id: UUID = SQLField(primary_key=True)
    tenant_id: str = SQLField(default="default", index=True, max_length=128)
    created_by_id: int | None = SQLField(
        default=None,
        foreign_key="user.id",
        index=True,
    )
    profile_id: str = SQLField(index=True, max_length=128)
    status: str = SQLField(index=True, max_length=32)
    workspace: str = SQLField(max_length=2048)
    data: dict = SQLField(sa_column=Column(JSON, nullable=False))
    created_at: datetime = SQLField(index=True)
    updated_at: datetime = SQLField(index=True)
