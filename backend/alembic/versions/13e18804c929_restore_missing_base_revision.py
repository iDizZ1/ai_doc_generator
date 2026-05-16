"""Restore missing historical base revision

Revision ID: 13e18804c929
Revises:
Create Date: 2026-03-05

Этот скрипт-заглушка восстанавливает отсутствующую в репозитории
историческую ревизию, которая уже записана в таблице alembic_version.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "13e18804c929"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # В учебном репозитории историческая "базовая" миграция отсутствовала.
    # Для воспроизводимого развёртывания создаём текущую схему из моделей.
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("users"):
        return

    from app.models.user import Base  # импортируем метаданные всех таблиц

    Base.metadata.create_all(bind=bind, checkfirst=True)


def downgrade() -> None:
    bind = op.get_bind()
    from app.models.user import Base

    Base.metadata.drop_all(bind=bind, checkfirst=True)
