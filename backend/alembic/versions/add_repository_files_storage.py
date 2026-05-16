"""Add repository files metadata table for object storage

Revision ID: add_repository_files_storage
Revises: add_user_role_rbac
Create Date: 2026-04-02
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "add_repository_files_storage"
down_revision: Union[str, None] = "add_user_role_rbac"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("repository_files"):
        return

    op.create_table(
        "repository_files",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("repository_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("content_type", sa.String(length=128), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["repository_id"], ["repositories.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("storage_key"),
    )

    op.create_index("ix_repository_files_repository_id", "repository_files", ["repository_id"], unique=False)
    op.create_index("ix_repository_files_owner_id", "repository_files", ["owner_id"], unique=False)
    op.create_index(
        "ix_repository_files_repo_created",
        "repository_files",
        ["repository_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_repository_files_repo_created", table_name="repository_files")
    op.drop_index("ix_repository_files_owner_id", table_name="repository_files")
    op.drop_index("ix_repository_files_repository_id", table_name="repository_files")
    op.drop_table("repository_files")
