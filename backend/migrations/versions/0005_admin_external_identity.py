"""Bind administrator accounts to verified external identity subjects."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0005_admin_external_identity"
down_revision: Union[str, None] = "0004_admin_rbac"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "admin_users",
        sa.Column("identity_provider", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "admin_users",
        sa.Column("subject_id", sa.String(length=255), nullable=True),
    )
    op.create_unique_constraint(
        "uq_admin_external_identity",
        "admin_users",
        ["tenant_id", "identity_provider", "subject_id"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_admin_external_identity", "admin_users", type_="unique")
    op.drop_column("admin_users", "subject_id")
    op.drop_column("admin_users", "identity_provider")
