# app/schemas/user.py
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from datetime import datetime
from uuid import UUID
from typing import Optional, Literal

# Схемы для аутентификации

class UserCreate(BaseModel):
    """Схема для регистрации пользователя"""
    email: EmailStr
    password: str = Field(..., min_length=8, description="Минимум 8 символов")
    full_name: str = Field(..., min_length=2, description="Полное имя")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "user@example.com",
                "password": "strongpassword123",
                "full_name": "Иван Иванов"
            }
        }
    )


class UserLogin(BaseModel):
    """Схема для входа"""
    email: EmailStr
    password: str
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "user@example.com",
                "password": "strongpassword123"
            }
        }
    )


class UserResponse(BaseModel):
    """Схема ответа с информацией о пользователе"""
    id: UUID
    email: str
    full_name: Optional[str] = None
    role: Literal["user", "admin"]
    is_active: bool
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    """Схема токенов"""
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"


class TokenRefresh(BaseModel):
    """Схема для обновления токена"""
    refresh_token: str


class TokenData(BaseModel):
    """Данные из токена"""
    user_id: Optional[UUID] = None
    email: Optional[str] = None
    role: Optional[Literal["user", "admin"]] = None
