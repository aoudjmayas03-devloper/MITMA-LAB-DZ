"""Add tenant scope to research experiment audit events.

Historical rows remain NULL and are intentionally excluded from tenant-scoped
administrator views because their original tenant cannot be inferred safely.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0014_research_audit_tenant_scope"
down_revision: Union[str, None] = "0013_ai_research_experiment_audit"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "ai_research_experiment_audit",
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_ai_research_experiment_audit_tenant",
        "ai_research_experiment_audit",
        "tenants",
        ["tenant_id"],
        ["id"],
    )
    op.create_index(
        "ix_ai_research_experiment_audit_tenant_created",
        "ai_research_experiment_audit",
        ["tenant_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_ai_research_experiment_audit_tenant_created",
        table_name="ai_research_experiment_audit",
    )
    op.drop_constraint(
        "fk_ai_research_experiment_audit_tenant",
        "ai_research_experiment_audit",
        type_="foreignkey",
    )
    op.drop_column("ai_research_experiment_audit", "tenant_id")
