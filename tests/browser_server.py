"""Local browser-test server using the real API and SQLite persistence."""

import asyncio
from datetime import UTC, datetime, timedelta

from app.core.db import create_db_and_tables, seed_default_governance_users
from app.models.ai_ssdlc import (
    AgentExecutionResult,
    ExecutorDescriptor,
    StageArtifact,
    WorkflowRun,
)
from app.services.ai_ssdlc_workflow import ai_ssdlc_workflow_service


class BrowserExecutor:
    def descriptors(self):
        return (ExecutorDescriptor(
            id="browser-test", kind="local_cli", available=True,
            version="Deterministic test fixture",
            capabilities=("security_reasoning", "structured_output"),
        ),)

    async def execute(self, request, preferences):
        await asyncio.sleep(1)
        now = datetime.now(UTC)
        summaries = {
            "design-risk": "Test fixture reviewed security requirements.",
            "verification": "Test fixture reviewed the repository and test report.",
            "release-decision": "Test fixture recommends review of collected evidence.",
        }
        return AgentExecutionResult(
            execution_id=request.execution_id, executor_id="browser-test",
            status="succeeded", started_at=now, completed_at=now,
            artifact=StageArtifact(
                stage_id=request.stage.id, summary=summaries[request.stage.id],
                conclusion="pass", evidence_refs=("README.md", "test-results.xml"),
            ),
        )


create_db_and_tables()
seed_default_governance_users()
ai_ssdlc_workflow_service.executors = BrowserExecutor()
for number in range(21):
    now = datetime.now(UTC) - timedelta(minutes=number + 1)
    ai_ssdlc_workflow_service.store.save(WorkflowRun(
        tenant_id="default", profile_id="browser-test-history",
        profile_version="1", workspace="Test fixture",
        status="approved", created_at=now, updated_at=now,
    ))

from app.api import ai_ssdlc  # noqa: E402
from app.main import app  # noqa: E402,F401

ai_ssdlc.get_executor_registry = lambda: ai_ssdlc_workflow_service.executors
