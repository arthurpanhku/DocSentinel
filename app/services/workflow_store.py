"""Persistence boundary for AI SSDLC workflow runs."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from fastapi.encoders import jsonable_encoder
from sqlmodel import Session, SQLModel, col, delete, select

from app.models.ai_ssdlc import RunHistory, RunSummary, WorkflowRun, WorkflowRunRecord


class WorkflowRunStore(Protocol):
    def history(self, tenant_id: str, offset: int, limit: int) -> RunHistory: ...

    def save(self, run: WorkflowRun) -> None: ...

    def get(self, run_id: str) -> WorkflowRun | None: ...

    def list(self, tenant_id: str | None = None) -> list[WorkflowRun]: ...

    def clear(self) -> None: ...


class MemoryWorkflowRunStore:
    def history(self, tenant_id: str, offset: int, limit: int) -> RunHistory:
        runs = sorted(
            (r for r in self.runs.values() if r.tenant_id == tenant_id),
            key=lambda r: (r.created_at, r.run_id), reverse=True,
        )
        return RunHistory(
            items=[RunSummary.model_validate(r, from_attributes=True)
                   for r in runs[offset:offset + limit]],
            has_more=len(runs) > offset + limit,
        )

    def __init__(self) -> None:
        self.runs: dict[str, WorkflowRun] = {}

    def save(self, run: WorkflowRun) -> None:
        self.runs[str(run.run_id)] = run.model_copy(deep=True)

    def get(self, run_id: str) -> WorkflowRun | None:
        run = self.runs.get(run_id)
        return run.model_copy(deep=True) if run else None

    def list(self, tenant_id: str | None = None) -> list[WorkflowRun]:
        return sorted(
            (
                run.model_copy(deep=True)
                for run in self.runs.values()
                if tenant_id is None or run.tenant_id == tenant_id
            ),
            key=lambda run: run.created_at,
            reverse=True,
        )

    def clear(self) -> None:
        self.runs.clear()


class SqlWorkflowRunStore:
    def history(self, tenant_id: str, offset: int, limit: int) -> RunHistory:
        r = WorkflowRunRecord
        query = (
            select(r.run_id, r.profile_id, r.workspace, r.status, r.created_at)
            .where(r.tenant_id == tenant_id)
            .order_by(col(r.created_at).desc(), col(r.run_id).desc())
            .offset(offset).limit(limit + 1)
        )
        with Session(self.engine) as session:
            rows = session.exec(query).all()
        return RunHistory(
            items=[RunSummary.model_validate(row, from_attributes=True)
                   for row in rows[:limit]],
            has_more=len(rows) > limit,
        )

    def __init__(self, engine, *, create_tables: bool = False) -> None:
        self.engine = engine
        if create_tables:
            SQLModel.metadata.create_all(engine, tables=[WorkflowRunRecord.__table__])

    def save(self, run: WorkflowRun) -> None:
        with Session(self.engine) as session:
            record = session.get(WorkflowRunRecord, run.run_id)
            values = {
                "tenant_id": run.tenant_id,
                "created_by_id": run.created_by_id,
                "profile_id": run.profile_id,
                "status": run.status,
                "workspace": run.workspace,
                "data": jsonable_encoder(run),
                "created_at": run.created_at,
                "updated_at": run.updated_at,
            }
            if record is None:
                record = WorkflowRunRecord(run_id=run.run_id, **values)
            else:
                for key, value in values.items():
                    setattr(record, key, value)
            session.add(record)
            session.commit()

    def get(self, run_id: str) -> WorkflowRun | None:
        try:
            parsed_id = UUID(str(run_id))
        except (TypeError, ValueError):
            return None
        with Session(self.engine) as session:
            record = session.get(WorkflowRunRecord, parsed_id)
            return WorkflowRun.model_validate(record.data) if record else None

    def list(self, tenant_id: str | None = None) -> list[WorkflowRun]:
        with Session(self.engine) as session:
            statement = select(WorkflowRunRecord)
            if tenant_id is not None:
                statement = statement.where(WorkflowRunRecord.tenant_id == tenant_id)
            records = session.exec(
                statement.order_by(col(WorkflowRunRecord.created_at).desc())
            ).all()
            return [WorkflowRun.model_validate(record.data) for record in records]

    def clear(self) -> None:
        with Session(self.engine) as session:
            session.exec(delete(WorkflowRunRecord))
            session.commit()
