"""add durable AI SSDLC workflow runs

Revision ID: a91d7c4b20e1
Revises: 8d4e7c91b203
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel

from alembic import op

revision: str = "a91d7c4b20e1"
down_revision: str | Sequence[str] | None = "8d4e7c91b203"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ai_ssdlc_workflow_runs",
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column(
            "tenant_id",
            sqlmodel.sql.sqltypes.AutoString(length=128),
            nullable=False,
            server_default="default",
        ),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column(
            "profile_id",
            sqlmodel.sql.sqltypes.AutoString(length=128),
            nullable=False,
        ),
        sa.Column(
            "status",
            sqlmodel.sql.sqltypes.AutoString(length=32),
            nullable=False,
        ),
        sa.Column(
            "workspace",
            sqlmodel.sql.sqltypes.AutoString(length=2048),
            nullable=False,
        ),
        sa.Column("data", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["user.id"]),
        sa.PrimaryKeyConstraint("run_id"),
    )
    for column in (
        "tenant_id",
        "created_by_id",
        "profile_id",
        "status",
        "created_at",
        "updated_at",
    ):
        op.create_index(
            op.f(f"ix_ai_ssdlc_workflow_runs_{column}"),
            "ai_ssdlc_workflow_runs",
            [column],
            unique=False,
        )


def downgrade() -> None:
    op.drop_table("ai_ssdlc_workflow_runs")
