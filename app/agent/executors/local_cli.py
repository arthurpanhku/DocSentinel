"""Read-only adapters for Claude Code and Codex installed on the host."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from app.models.ai_ssdlc import (
    AgentExecutionRequest,
    AgentExecutionResult,
    ExecutorDescriptor,
    StageArtifact,
)

from .base import parse_stage_artifact

_CAPABILITIES = (
    "repository_read",
    "security_reasoning",
    "structured_output",
    "tool_execution",
)


def _safe_environment() -> dict[str, str]:
    """Pass only runtime/auth essentials, never the application's full environment."""

    allowed = {
        "HOME",
        "PATH",
        "LANG",
        "LC_ALL",
        "TMPDIR",
        "CODEX_HOME",
        "CLAUDE_CONFIG_DIR",
        "SSL_CERT_FILE",
        "SSL_CERT_DIR",
    }
    return {key: value for key, value in os.environ.items() if key in allowed}


async def _run_process(
    args: list[str],
    *,
    cwd: str,
    timeout_seconds: int,
    max_output_bytes: int,
) -> tuple[int, str, str]:
    process = await asyncio.create_subprocess_exec(
        *args,
        cwd=cwd,
        env=_safe_environment(),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(
            process.communicate(),
            timeout=timeout_seconds,
        )
    except TimeoutError:
        process.kill()
        await process.communicate()
        raise
    if len(stdout) > max_output_bytes or len(stderr) > max_output_bytes:
        raise ValueError("Executor output exceeded the configured byte limit")
    return (
        int(process.returncode or 0),
        stdout.decode("utf-8", errors="replace"),
        stderr.decode("utf-8", errors="replace"),
    )


def _version(binary: str) -> str | None:
    path = shutil.which(binary)
    if path is None:
        return None
    import subprocess

    try:
        completed = subprocess.run(
            [path, "--version"],
            capture_output=True,
            check=False,
            text=True,
            timeout=2,
            env=_safe_environment(),
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return (completed.stdout or completed.stderr).strip().splitlines()[0][:200]


class ClaudeCodeExecutor:
    executor_id = "claude-code"

    def describe(self) -> ExecutorDescriptor:
        binary = shutil.which("claude")
        return ExecutorDescriptor(
            id=self.executor_id,
            kind="local_cli",
            available=binary is not None,
            version=_version("claude"),
            capabilities=_CAPABILITIES,
            reason=None if binary else "claude executable was not found on PATH",
        )

    async def execute(self, request: AgentExecutionRequest) -> AgentExecutionResult:
        started = datetime.now(UTC)
        binary = shutil.which("claude")
        if binary is None:
            return _failure(request, self.executor_id, started, "claude is unavailable")
        schema = json.dumps(StageArtifact.model_json_schema(), separators=(",", ":"))
        args = [
            binary,
            "--print",
            "--safe-mode",
            "--output-format",
            "json",
            "--json-schema",
            schema,
            "--permission-mode",
            "plan",
            "--tools",
            "Read,Glob,Grep",
            "--no-session-persistence",
            request.prompt,
        ]
        try:
            code, stdout, stderr = await _run_process(
                args,
                cwd=request.workspace,
                timeout_seconds=request.timeout_seconds,
                max_output_bytes=request.max_output_bytes,
            )
            if code != 0:
                return _failure(
                    request,
                    self.executor_id,
                    started,
                    f"claude exited with {code}: {stderr[-1000:]}",
                )
            artifact = parse_stage_artifact(stdout, stage_id=request.stage.id)
            return _success(request, self.executor_id, started, artifact, code)
        except TimeoutError:
            return _failure(
                request,
                self.executor_id,
                started,
                "claude execution timed out",
                status="timed_out",
            )
        except Exception as exc:
            return _failure(request, self.executor_id, started, str(exc))


class CodexExecutor:
    executor_id = "codex"

    def describe(self) -> ExecutorDescriptor:
        binary = shutil.which("codex")
        return ExecutorDescriptor(
            id=self.executor_id,
            kind="local_cli",
            available=binary is not None,
            version=_version("codex"),
            capabilities=_CAPABILITIES,
            reason=None if binary else "codex executable was not found on PATH",
        )

    async def execute(self, request: AgentExecutionRequest) -> AgentExecutionResult:
        started = datetime.now(UTC)
        binary = shutil.which("codex")
        if binary is None:
            return _failure(request, self.executor_id, started, "codex is unavailable")
        with tempfile.TemporaryDirectory(prefix="docsentinel-codex-") as temp_dir:
            schema_path = Path(temp_dir) / "stage-artifact.schema.json"
            output_path = Path(temp_dir) / "stage-artifact.json"
            schema_path.write_text(
                json.dumps(StageArtifact.model_json_schema()),
                encoding="utf-8",
            )
            args = [
                binary,
                "exec",
                "--sandbox",
                "read-only",
                "--ephemeral",
                "--ignore-user-config",
                "--skip-git-repo-check",
                "--output-schema",
                str(schema_path),
                "--output-last-message",
                str(output_path),
                "--cd",
                request.workspace,
                request.prompt,
            ]
            try:
                code, _stdout, stderr = await _run_process(
                    args,
                    cwd=request.workspace,
                    timeout_seconds=request.timeout_seconds,
                    max_output_bytes=request.max_output_bytes,
                )
                if code != 0:
                    return _failure(
                        request,
                        self.executor_id,
                        started,
                        f"codex exited with {code}: {stderr[-1000:]}",
                    )
                if not output_path.exists():
                    return _failure(
                        request,
                        self.executor_id,
                        started,
                        "codex did not write its structured result",
                    )
                artifact = parse_stage_artifact(
                    output_path.read_text(encoding="utf-8"),
                    stage_id=request.stage.id,
                )
                return _success(request, self.executor_id, started, artifact, code)
            except TimeoutError:
                return _failure(
                    request,
                    self.executor_id,
                    started,
                    "codex execution timed out",
                    status="timed_out",
                )
            except Exception as exc:
                return _failure(request, self.executor_id, started, str(exc))


def _success(
    request: AgentExecutionRequest,
    executor_id: str,
    started: datetime,
    artifact: StageArtifact,
    exit_code: int,
) -> AgentExecutionResult:
    return AgentExecutionResult(
        execution_id=request.execution_id,
        executor_id=executor_id,
        status="succeeded",
        started_at=started,
        completed_at=datetime.now(UTC),
        artifact=artifact,
        trace={"exit_code": exit_code, "mode": request.mode},
    )


def _failure(
    request: AgentExecutionRequest,
    executor_id: str,
    started: datetime,
    error: str,
    *,
    status: str = "failed",
) -> AgentExecutionResult:
    return AgentExecutionResult(
        execution_id=request.execution_id,
        executor_id=executor_id,
        status=status,
        started_at=started,
        completed_at=datetime.now(UTC),
        error=error[:2000],
        trace={"mode": request.mode},
    )
