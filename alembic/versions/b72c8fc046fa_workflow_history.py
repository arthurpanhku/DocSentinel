"""Index the tenant's ordered workflow history."""

from alembic import op

revision = "b72c8fc046fa"
down_revision = "a91d7c4b20e1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_workflow_tenant_history", "ai_ssdlc_workflow_runs",
        ["tenant_id", "created_at", "run_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_workflow_tenant_history", table_name="ai_ssdlc_workflow_runs")
