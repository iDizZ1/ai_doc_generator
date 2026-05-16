"""Restore missing refresh-token rotation revision

Revision ID: add_rt_rotation_v1
Revises: add_optimized_indexes
Create Date: 2026-04-02

Заглушка для восстановления непрерывности графа миграций.
"""
from typing import Sequence, Union


# revision identifiers, used by Alembic.
revision: str = "add_rt_rotation_v1"
down_revision: Union[str, None] = "add_optimized_indexes"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # No-op: historical revision placeholder.
    pass


def downgrade() -> None:
    # No-op for placeholder revision.
    pass
