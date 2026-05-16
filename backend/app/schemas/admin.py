from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RoleUpdateRequest(BaseModel):
    """Схема для изменения роли пользователя администратором."""

    role: Literal["user", "admin"] = Field(..., description="Новая роль пользователя")


class UserActivationRequest(BaseModel):
    """Схема для изменения флага активности пользователя."""

    is_active: bool = Field(..., description="Активен ли пользователь")


class AdminUserResponse(BaseModel):
    """Схема пользователя для административного API."""

    id: UUID
    email: str
    full_name: Optional[str] = None
    role: Literal["user", "admin"]
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AdminActionResponse(BaseModel):
    """Универсальный ответ для административных операций."""

    message: str
