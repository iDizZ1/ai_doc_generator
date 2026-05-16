# backend/app/models/user.py 
from sqlalchemy import Column, String, Text, ForeignKey, JSON, DateTime, Integer, Float, Boolean, Index, func, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime
import uuid

Base = declarative_base()


class UserRole:
    """Поддерживаемые роли пользователя"""
    USER = "user"
    ADMIN = "admin"

class User(Base):
    """Модель пользователя"""
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    role = Column(String(20), nullable=False, default=UserRole.USER, server_default=UserRole.USER, index=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Связи с lazy loading для оптимизации
    repositories = relationship("Repository", back_populates="user", cascade="all, delete-orphan", lazy="dynamic")
    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan", lazy="select")
    
    __table_args__ = (
        Index('ix_users_is_active', 'is_active'),
        CheckConstraint("role IN ('user', 'admin')", name='ck_users_role_valid'),
    )


class RefreshToken(Base):
    """Модель для хранения refresh токенов"""
    __tablename__ = "refresh_tokens"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token = Column(String(512), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)  # Индекс для очистки истёкших токенов
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    jti = Column(String(64), nullable=False, unique=True, default=lambda: str(uuid.uuid4()).replace('-', ''))
    is_revoked = Column(Boolean, nullable=False, default=False, server_default='false')
    issued_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    
    # Связь
    user = relationship("User", back_populates="refresh_tokens")
    
    __table_args__ = (
        Index('ix_refresh_tokens_user_expires', 'user_id', 'expires_at'),
    )


class Repository(Base):
    """Модель репозитория"""
    __tablename__ = "repositories"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    url = Column(String(512), nullable=False)
    description = Column(Text, nullable=True)
    language = Column(String(50), nullable=True, index=True)  # Индекс для фильтрации по языку
    stars = Column(Integer, default=0)
    forks = Column(Integer, default=0)
    last_analyzed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Связи с оптимизированным lazy loading
    user = relationship("User", back_populates="repositories")
    analysis_jobs = relationship("AnalysisJob", back_populates="repository", cascade="all, delete-orphan", lazy="dynamic")
    documentations = relationship("Documentation", back_populates="repository", cascade="all, delete-orphan", lazy="select")
    files = relationship("RepositoryFile", back_populates="repository", cascade="all, delete-orphan", lazy="select")
    
    __table_args__ = (
        Index('ix_repositories_user_url', 'user_id', 'url', unique=True),
        Index('ix_repositories_user_created', 'user_id', 'created_at'),
    )


class AnalysisJob(Base):
    """Модель для отслеживания задач анализа"""
    __tablename__ = "analysis_jobs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repository_id = Column(UUID(as_uuid=True), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(50), nullable=False, default="pending", index=True)  # pending, processing, completed, failed
    progress = Column(Integer, nullable=False, default=0)  # 0-100
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Связи
    repository = relationship("Repository", back_populates="analysis_jobs")
    documentation = relationship("Documentation", back_populates="analysis_job", uselist=False, cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('ix_analysis_jobs_repo_status', 'repository_id', 'status'),
    )


class Documentation(Base):
    """Модель для хранения сгенерированной документации"""
    
    __tablename__ = "documentation"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repository_id = Column(UUID(as_uuid=True), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True)
    analysis_job_id = Column(UUID(as_uuid=True), ForeignKey("analysis_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Содержимое
    title = Column(String(255), nullable=False)
    summary = Column(Text, nullable=False)
    full_documentation = Column(Text, nullable=False)
    
    # Метаданные
    structure = Column(JSON, nullable=True)
    languages = Column(JSON, nullable=True)
    key_files = Column(JSON, nullable=True)
    
    # Статистика
    files_analyzed = Column(Integer, default=0)
    tokens_used = Column(Float, default=0)
    

    version = Column(Integer, default=1, nullable=False)
    is_latest = Column(Boolean, default=True, nullable=False, index=True)  

    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Связи
    repository = relationship("Repository", back_populates="documentations")
    analysis_job = relationship("AnalysisJob", back_populates="documentation")
    
    __table_args__ = (
        Index('ix_documentation_repo_latest', 'repository_id', 'is_latest'),
        Index('ix_documentation_created', 'created_at'),
    )


class RepositoryFile(Base):
    """Файл, загруженный пользователем и привязанный к репозиторию"""
    __tablename__ = "repository_files"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repository_id = Column(UUID(as_uuid=True), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    original_filename = Column(String(255), nullable=False)
    content_type = Column(String(128), nullable=False)
    size_bytes = Column(Integer, nullable=False)
    storage_key = Column(String(512), nullable=False, unique=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    repository = relationship("Repository", back_populates="files")
    owner = relationship("User")

    __table_args__ = (
        Index("ix_repository_files_repo_created", "repository_id", "created_at"),
    )
