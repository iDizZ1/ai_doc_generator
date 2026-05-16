"""Add optimized indexes for better performance

Revision ID: add_optimized_indexes
Revises: 
Create Date: 2024-12-18

Добавляет оптимизированные индексы для улучшения производительности SQL запросов.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'add_optimized_indexes'
down_revision: Union[str, None] = '13e18804c929'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Добавляет оптимизированные индексы.
    """
    
    # Users table
    op.create_index(
        'ix_users_is_active', 
        'users', 
        ['is_active'],
        if_not_exists=True
    )
    
    # Refresh tokens table
    op.create_index(
        'ix_refresh_tokens_user_expires',
        'refresh_tokens',
        ['user_id', 'expires_at'],
        if_not_exists=True
    )
    
    # Repositories table
    op.create_index(
        'ix_repositories_user_id',
        'repositories',
        ['user_id'],
        if_not_exists=True
    )
    
    op.create_index(
        'ix_repositories_user_url',
        'repositories',
        ['user_id', 'url'],
        unique=True,
        if_not_exists=True
    )
    
    op.create_index(
        'ix_repositories_user_created',
        'repositories',
        ['user_id', 'created_at'],
        if_not_exists=True
    )
    
    op.create_index(
        'ix_repositories_language',
        'repositories',
        ['language'],
        if_not_exists=True
    )
    
    # Analysis jobs table
    op.create_index(
        'ix_analysis_jobs_repo_id',
        'analysis_jobs',
        ['repository_id'],
        if_not_exists=True
    )
    
    op.create_index(
        'ix_analysis_jobs_status',
        'analysis_jobs',
        ['status'],
        if_not_exists=True
    )
    
    op.create_index(
        'ix_analysis_jobs_repo_status',
        'analysis_jobs',
        ['repository_id', 'status'],
        if_not_exists=True
    )
    
    # Documentation table
    op.create_index(
        'ix_documentation_repo_id',
        'documentation',
        ['repository_id'],
        if_not_exists=True
    )
    
    op.create_index(
        'ix_documentation_repo_latest',
        'documentation',
        ['repository_id', 'is_latest'],
        if_not_exists=True
    )
    
    op.create_index(
        'ix_documentation_created',
        'documentation',
        ['created_at'],
        if_not_exists=True
    )


def downgrade() -> None:
    """
    Удаляет добавленные индексы.
    """
    # Documentation
    op.drop_index('ix_documentation_created', table_name='documentation')
    op.drop_index('ix_documentation_repo_latest', table_name='documentation')
    op.drop_index('ix_documentation_repo_id', table_name='documentation')
    
    # Analysis jobs
    op.drop_index('ix_analysis_jobs_repo_status', table_name='analysis_jobs')
    op.drop_index('ix_analysis_jobs_status', table_name='analysis_jobs')
    op.drop_index('ix_analysis_jobs_repo_id', table_name='analysis_jobs')
    
    # Repositories
    op.drop_index('ix_repositories_language', table_name='repositories')
    op.drop_index('ix_repositories_user_created', table_name='repositories')
    op.drop_index('ix_repositories_user_url', table_name='repositories')
    op.drop_index('ix_repositories_user_id', table_name='repositories')
    
    # Refresh tokens
    op.drop_index('ix_refresh_tokens_user_expires', table_name='refresh_tokens')
    
    # Users
    op.drop_index('ix_users_is_active', table_name='users')
