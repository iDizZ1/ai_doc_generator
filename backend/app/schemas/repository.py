# backend/app/schemas/repository.py
from pydantic import BaseModel, HttpUrl, Field, ConfigDict
from datetime import datetime
from uuid import UUID
from typing import Optional

class RepositoryBase(BaseModel):
    """Базовая схема репозитория"""
    name: str = Field(..., min_length=1, max_length=255, description="Название репозитория")
    url: str = Field(..., description="URL репозитория на GitHub")
    description: Optional[str] = Field(None, description="Описание репозитория")
    language: Optional[str] = Field(None, max_length=100, description="Основной язык программирования")


class RepositoryCreate(RepositoryBase):
    """Схема для создания репозитория"""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "my-awesome-project",
                "url": "https://github.com/username/my-awesome-project",
                "description": "Описание проекта",
                "language": "Python"
            }
        }
    )


class RepositoryUpdate(BaseModel):
    """Схема для обновления репозитория"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    language: Optional[str] = Field(None, max_length=100)


class RepositoryResponse(RepositoryBase):
    """Схема ответа с информацией о репозитории"""
    id: UUID
    user_id: UUID
    last_analyzed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class RepositoryListResponse(BaseModel):
    """Схема списка репозиториев"""
    repositories: list[RepositoryResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
