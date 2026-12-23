from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import pytest

from app.agent.executors.api import ConfiguredAPIExecutor
from app.agent.executors.base import parse_stage_artifact
from app.core.config import settings
from app.models.ai_ssdlc import (
    AgentExecutionRequest,
    AgentExecutionResult,
    ExecutorDescriptor,
    StageArtifact,
    StageFinding,
)
from app.services.ai_ssdlc_workflow import (
    AISSDLCWorkflowService,
    collect_machine_evidence,
    collect_repository_context,
    resolve_workspace,
)
from app.services.workflow_profiles import WorkflowProfileRegistry
from app.services.workflow_store import MemoryWorkflowRunStore


class FixtureExecutorRegistry:
    def descriptors(self):
        return (
            ExecutorDescriptor(
                id="fixture",
                kind="local_cli",
                available=True,
                capabilities=("security_reasoning", "structured_output"),
            ),
        )

    async def execute(
        self,
        request: AgentExecutionRequest,
        preferences: tuple[str, ...],
    ) -> AgentExecutionResult:
        assert preferences == ("fixture",)
        findings = ()
        conclusion = "pass"
        if request.stage.id == "verification":
            findings = (
                StageFinding(
                    id="V-1",
                    control_id="PW.7",
                    severity="medium",
                    title="Coverage gap",
                    description="A security regression test is missing.",
                    evidence_refs=("tests/",),
                ),
            )
            conclusion = "conditional"
        now = datetime.now(UTC)
        return AgentExecutionResult(
            execution_id=request.execution_id,
            executor_id="fixture",
            status="succeeded",
            started_at=now,
            completed_at=now,
            artifact=StageArtifact(
                stage_id=request.stage.id,
                summary=f"Completed {request.stage.id}",
                conclusion=conclusion,
                findings=findings,
                evidence_refs=("README.md",),
                standard_refs=("NIST SSDF",),
            ),
        )


def test_assurance_profile_is_configurable_and_standards_mapped():
    profile = WorkflowProfileRegistry("workflow_profiles").get("assurance-loop")

    assert [stage.id for stage in profile.stages] == [
        "design-risk",
        "verification",
        "release-decision",
    ]
    frameworks = {
        reference.framework
        for stage in profile.stages
        for reference in stage.standards
    }
    assert {"NIST SSDF", "OWASP SAMM", "ISO/IEC 27034", "SLSA"} <= frameworks
    assert profile.gate_policy.require_human_approval is True


def test_repository_context_is_bounded_and_omits_secrets(tmp_path):
    (tmp_path / "README.md").write_text("safe architecture", encoding="utf-8")
    (tmp_path / "config.py").write_text(
        'OPENAI_API_KEY="should-redact"',
        encoding="utf-8",
    )
    (tmp_path / ".env").write_text("SECRET=never-include", encoding="utf-8")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "ignored.js").write_text(
        "ignored",
        encoding="utf-8",
    )

    context = collect_repository_context(tmp_path, max_bytes=4096)

    assert "safe architecture" in context
    assert "never-include" not in context
    assert "should-redact" not in context
    assert "[REDACTED]" in context
    assert "ignored.js" not in context
    assert len(context.encode("utf-8")) <= 4096


def test_workspace_must_be_under_an_allowed_root(tmp_path, monkeypatch):
    allowed = tmp_path / "allowed"
    denied = tmp_path / "denied"
    allowed.mkdir()
    denied.mkdir()
    monkeypatch.setattr(settings, "AI_SSDLC_WORKSPACE_ROOTS", str(allowed))

    assert resolve_workspace(".") == allowed.resolve()
    with pytest.raises(ValueError, match="relative path"):
        resolve_workspace("../denied")
    with pytest.raises(ValueError, match="relative path"):
        resolve_workspace(str(denied))


def test_cli_wrapped_structured_output_is_validated():
    artifact = parse_stage_artifact(
        '{"structured_output":{"stage_id":"verification","summary":"ok",'
        '"conclusion":"pass"}}',
        stage_id="verification",
    )
    assert artifact.stage_id == "verification"
    assert artifact.conclusion == "pass"


def test_remote_api_repository_context_requires_explicit_opt_in(monkeypatch):
    monkeypatch.setattr(settings, "AI_SSDLC_ALLOW_API_REPOSITORY_CONTEXT", False)

    descriptor = ConfiguredAPIExecutor().describe()

    assert descriptor.available is False
    assert "disabled" in (descriptor.reason or "")


def test_only_real_test_artifacts_become_test_report_evidence(tmp_path):
    (tmp_path / "test-results.xml").write_text(
        '<testsuite tests="1" failures="0"></testsuite>',
        encoding="utf-8",
    )
    (tmp_path / "verification-summary.md").write_text(
        "AI says tests passed",
        encoding="utf-8",
    )

    evidence = collect_machine_evidence(tmp_path)

    assert [item.kind for item in evidence] == ["test-report"]
    assert evidence[0].validation.status == "valid"


@pytest.mark.asyncio
async def test_design_verification_release_loop_requires_human_approval(
    tmp_path,
    monkeypatch,
):
    (tmp_path / "README.md").write_text("# Example service", encoding="utf-8")
    (tmp_path / "test-results.xml").write_text(
        '<testsuite tests="1" failures="0"></testsuite>',
        encoding="utf-8",
    )
    monkeypatch.setattr(settings, "AI_SSDLC_WORKSPACE_ROOTS", str(tmp_path))
    service = AISSDLCWorkflowService(
        store=MemoryWorkflowRunStore(),
        executors=FixtureExecutorRegistry(),
        profiles=WorkflowProfileRegistry("workflow_profiles"),
    )

    created = await service.create_run(
        profile_id="assurance-loop",
        workspace=".",
        tenant_id="tenant-a",
        created_by_id=7,
        preferred_executors=("fixture",),
    )
    for _ in range(100):
        run = service.get(str(created.run_id), tenant_id="tenant-a")
        if run.status not in {"pending", "running"}:
            break
        await asyncio.sleep(0.01)

    assert run.status == "review_pending"
    assert run.gate_decision is not None
    assert run.gate_decision.outcome == "conditional"
    assert [stage.status for stage in run.stages] == [
        "completed",
        "completed",
        "completed",
    ]
    assert len(run.evidence) == 4

    approved = service.review(
        str(run.run_id),
        action="approve",
        actor_id=9,
        actor_name="security-approver",
        tenant_id="tenant-a",
        comment="Evidence reviewed.",
    )
    assert approved.status == "approved"
    assert approved.approval is not None
    assert approved.approval.actor_id == 9


@pytest.mark.asyncio
async def test_workflow_fails_closed_without_real_test_evidence(tmp_path, monkeypatch):
    (tmp_path / "README.md").write_text("# Example service", encoding="utf-8")
    monkeypatch.setattr(settings, "AI_SSDLC_WORKSPACE_ROOTS", str(tmp_path))
    service = AISSDLCWorkflowService(
        store=MemoryWorkflowRunStore(),
        executors=FixtureExecutorRegistry(),
        profiles=WorkflowProfileRegistry("workflow_profiles"),
    )
    created = await service.create_run(
        profile_id="assurance-loop",
        workspace=".",
        tenant_id="tenant-a",
        created_by_id=7,
        preferred_executors=("fixture",),
    )
    for _ in range(100):
        run = service.get(str(created.run_id), tenant_id="tenant-a")
        if run.status not in {"pending", "running"}:
            break
        await asyncio.sleep(0.01)

    assert run.status == "blocked"
    assert run.gate_decision is not None
    assert run.gate_decision.outcome == "insufficient_evidence"
    assert any("test-report" in reason for reason in run.gate_decision.reasons)


@pytest.mark.asyncio
async def test_running_workflow_can_be_cancelled(tmp_path, monkeypatch):
    class SlowRegistry(FixtureExecutorRegistry):
        async def execute(self, request, preferences):
            await asyncio.sleep(60)

    (tmp_path / "README.md").write_text("# Service", encoding="utf-8")
    monkeypatch.setattr(settings, "AI_SSDLC_WORKSPACE_ROOTS", str(tmp_path))
    service = AISSDLCWorkflowService(
        store=MemoryWorkflowRunStore(),
        executors=SlowRegistry(),
        profiles=WorkflowProfileRegistry("workflow_profiles"),
    )
    run = await service.create_run(
        profile_id="assurance-loop",
        workspace=".",
        tenant_id="tenant-a",
        created_by_id=7,
        preferred_executors=("fixture",),
    )

    cancelled = service.cancel(str(run.run_id), tenant_id="tenant-a")
    await asyncio.sleep(0)

    assert cancelled.status == "cancelled"
    assert service.get(str(run.run_id), tenant_id="tenant-a").status == "cancelled"


def test_ai_ssdlc_discovery_api_exposes_profiles_and_host_executors(client):
    profiles = client.get("/api/v1/ai-ssdlc/profiles")
    executors = client.get("/api/v1/ai-ssdlc/executors")

    assert profiles.status_code == 200
    assert profiles.json()[0]["id"] == "assurance-loop"
    assert [stage["id"] for stage in profiles.json()[0]["stages"]] == [
        "design-risk",
        "verification",
        "release-decision",
    ]
    assert executors.status_code == 200
    executor_ids = {item["id"] for item in executors.json()}
    assert {"claude-code", "codex", "configured-api"} <= executor_ids
