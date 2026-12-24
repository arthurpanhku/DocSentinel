from datetime import UTC, datetime
from uuid import UUID

import pytest
from sqlmodel import create_engine

from app.models.ai_ssdlc import WorkflowRun
from app.services.workflow_store import MemoryWorkflowRunStore, SqlWorkflowRunStore


@pytest.mark.parametrize("backend", ["memory", "sqlite"])
def test_history_pages_scope_order_and_projection(backend, tmp_path):
    store = (
        MemoryWorkflowRunStore() if backend == "memory"
        else SqlWorkflowRunStore(create_engine(f"sqlite:///{tmp_path}/runs.db"),
                                 create_tables=True)
    )
    now = datetime.now(UTC)
    for i, tenant in enumerate(["alpha", "beta", "alpha"], start=1):
        store.save(WorkflowRun(
            run_id=UUID(int=i), profile_id="test", profile_version="1",
            workspace=".", tenant_id=tenant, created_at=now, updated_at=now,
        ))
    first = store.history("alpha", 0, 1)
    last = store.history("alpha", 1, 1)
    assert [first.items[0].run_id.int, last.items[0].run_id.int] == [3, 1]
    assert first.has_more and not last.has_more
    assert "evidence" not in first.items[0].model_dump()
    assert store.history("other", 0, 1).items == []


def test_history_api_bounds(client):
    assert client.get("/api/v1/ai-ssdlc/history?limit=101").status_code == 422
    assert client.get("/api/v1/ai-ssdlc/history?offset=-1").status_code == 422
    response = client.get("/api/v1/ai-ssdlc/history?limit=1")
    assert response.status_code == 200
    assert set(response.json()) == {"items", "has_more"}
