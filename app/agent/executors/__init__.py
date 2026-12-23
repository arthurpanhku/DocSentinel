"""Provider-neutral execution adapters for host and API agents."""

from .base import AgentExecutor
from .registry import ExecutorRegistry, get_executor_registry

__all__ = ["AgentExecutor", "ExecutorRegistry", "get_executor_registry"]
