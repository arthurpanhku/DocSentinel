"""Executor protocol and shared parsing helpers."""

from __future__ import annotations

import json
from typing import Protocol

from app.models.ai_ssdlc import (
    AgentExecutionRequest,
    AgentExecutionResult,
    ExecutorDescriptor,
    StageArtifact,
)


class AgentExecutor(Protocol):
    executor_id: str

    def describe(self) -> ExecutorDescriptor: ...

    async def execute(self, request: AgentExecutionRequest) -> AgentExecutionResult: ...


def parse_stage_artifact(payload: str, *, stage_id: str) -> StageArtifact:
    """Extract a schema-valid artifact from direct or CLI-wrapped JSON output."""

    try:
        value = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise ValueError("Executor did not return valid JSON") from exc

    candidate = _find_artifact(value)
    if candidate is None:
        raise ValueError("Executor JSON did not contain a stage artifact")
    candidate.setdefault("stage_id", stage_id)
    artifact = StageArtifact.model_validate(candidate)
    if artifact.stage_id != stage_id:
        raise ValueError(
            f"Executor returned stage {artifact.stage_id!r}; expected {stage_id!r}"
        )
    return artifact


def _find_artifact(value: object) -> dict | None:
    if isinstance(value, dict):
        if {"summary", "conclusion"}.issubset(value):
            return value
        for key in ("structured_output", "result", "output", "content"):
            nested = value.get(key)
            found = _find_artifact(nested)
            if found is not None:
                return found
        for nested in value.values():
            found = _find_artifact(nested)
            if found is not None:
                return found
    elif isinstance(value, list):
        for item in value:
            found = _find_artifact(item)
            if found is not None:
                return found
    elif isinstance(value, str):
        try:
            return _find_artifact(json.loads(value))
        except json.JSONDecodeError:
            return None
    return None
