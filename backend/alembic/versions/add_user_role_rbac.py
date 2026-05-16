"""Add user role column for RBAC

Revision ID: add_user_role_rbac
Revises: add_optimized_indexes
Create Date: 2026-03-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "add_user_role_rbac"
down_revision: Union[str, None] = "add_rt_rotation_v1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    columns = {column["name"] for column in inspector.get_columns("users")}
    indexes = {index["name"] for index in inspector.get_indexes("users")}
    constraints = {constraint["name"] for constraint in inspector.get_check_constraints("users")}

    if "role" not in columns:
        op.add_column(
            "users",
            sa.Column("role", sa.String(length=20), nullable=False, server_default="user"),
        )

    if "ix_users_role" not in indexes:
        op.create_index("ix_users_role", "users", ["role"], unique=False)

    if "ck_users_role_valid" not in constraints:
        op.create_check_constraint(
            "ck_users_role_valid",
            "users",
            "role IN ('user', 'admin')",
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    columns = {column["name"] for column in inspector.get_columns("users")}
    indexes = {index["name"] for index in inspector.get_indexes("users")}
    constraints = {constraint["name"] for constraint in inspector.get_check_constraints("users")}

    if "ck_users_role_valid" in constraints:
        op.drop_constraint("ck_users_role_valid", "users", type_="check")

    if "ix_users_role" in indexes:
        op.drop_index("ix_users_role", table_name="users")

    if "role" in columns:
        op.drop_column("users", "role")
