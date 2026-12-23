"""Capability-aware executor selection with explicit fallback."""

from __future__ import annotations

from functools import lru_cache

from app.models.ai_ssdlc import (
    AgentExecutionRequest,
    AgentExecutionResult,
    ExecutorDescriptor,
)

from .api import ConfiguredAPIExecutor
from .base import AgentExecutor
from .local_cli import ClaudeCodeExecutor, CodexExecutor


class ExecutorRegistry:
    def __init__(self, executors: tuple[AgentExecutor, ...] | None = None) -> None:
        configured = executors or (
            ClaudeCodeExecutor(),
            CodexExecutor(),
            ConfiguredAPIExecutor(),
        )
        self._executors = {executor.executor_id: executor for executor in configured}

    def descriptors(self) -> tuple[ExecutorDescriptor, ...]:
        return tuple(executor.describe() for executor in self._executors.values())

    async def execute(
        self,
        request: AgentExecutionRequest,
        preferences: tuple[str, ...],
    ) -> AgentExecutionResult:
        errors: list[str] = []
        required = set(request.stage.required_capabilities)
        for executor_id in preferences:
            executor = self._executors.get(executor_id)
            if executor is None:
                errors.append(f"{executor_id}: not registered")
                continue
            descriptor = executor.describe()
            if not descriptor.available:
                errors.append(f"{executor_id}: {descriptor.reason or 'unavailable'}")
                continue
            if not required.issubset(descriptor.capabilities):
                missing = ", ".join(sorted(required - set(descriptor.capabilities)))
                errors.append(f"{executor_id}: missing capabilities {missing}")
                continue
            result = await executor.execute(request)
            if result.status == "succeeded":
                return result
            errors.append(f"{executor_id}: {result.error or result.status}")
        raise RuntimeError("No executor completed the stage: " + "; ".join(errors))


@lru_cache(maxsize=1)
def get_executor_registry() -> ExecutorRegistry:
    return ExecutorRegistry()
