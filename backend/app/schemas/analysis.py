# backend/app/schemas/analysis.py
from pydantic import BaseModel, Field, ConfigDict, field_validator
from datetime import datetime
from uuid import UUID
from typing import Optional, Dict, List, Any

class DocumentationResponse(BaseModel):
    """Ответ с документацией"""
    id: UUID
    repository_id: UUID
    title: str
    summary: str
    full_documentation: str
    structure: Optional[Dict[str, Any]] = None
    languages: Optional[Dict[str, Any]] = None
    key_files: Dict[str, Any] = {}  # Гарантированно Dict, не может быть list
    files_analyzed: int
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)
    
    @field_validator('key_files', mode='before')
    @classmethod
    def fix_key_files_type(cls, v):
        """Конвертирует список в словарь если нужно"""
        if isinstance(v, list):
            # Если это список, конвертируем в пустой словарь
            return {}
        if v is None:
            return {}
        return v
    
    @field_validator('languages', mode='before')
    @classmethod
    def fix_languages_type(cls, v):
        """Конвертирует список в словарь если нужно"""
        if isinstance(v, list):
            return {}
        if v is None:
            return {}
        return v


class AnalysisJobResponse(BaseModel):
    """Ответ с информацией о задаче анализа"""
    id: UUID
    repository_id: UUID
    status: str 
    progress: int  # 0-100
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    
    # Информация о документации если готова
    documentation: Optional[DocumentationResponse] = None
    
    model_config = ConfigDict(from_attributes=True)


class AnalysisRequest(BaseModel):
    """Запрос на анализ репозитория"""
    repository_id: UUID = Field(..., description="ID репозитория для анализа")


class AnalysisStatusResponse(BaseModel):
    """Статус анализа"""
    status: str
    progress: int
    message: str