# app/services/auth_service.py
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.user import User, RefreshToken
from app.schemas.user import UserCreate
from app.core.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.core.config import settings


class AuthService:
    """Сервис для работы с аутентификацией"""

    @staticmethod
    def create_user(db: Session, user_data: UserCreate) -> User:
        """Создание нового пользователя"""
        existing_user = db.query(User).filter(User.email == user_data.email).first()
        if existing_user:
            raise ValueError("Пользователь с таким email уже существует")

        hashed_password = get_password_hash(user_data.password)
        db_user = User(
            email=user_data.email,
            password_hash=hashed_password,
            full_name=user_data.full_name,
            is_active=True,
        )

        try:
            db.add(db_user)
            db.commit()
            db.refresh(db_user)
            return db_user
        except IntegrityError:
            db.rollback()
            raise ValueError("Ошибка при создании пользователя")

    @staticmethod
    def authenticate_user(db: Session, email: str, password: str):
        """Аутентификация пользователя"""
        user = db.query(User).filter(User.email == email).first()
        if not user:
            return None
        if not verify_password(password, user.password_hash):
            return None
        if not user.is_active:
            return None
        return user

    @staticmethod
    def create_tokens(db: Session, user: User) -> dict:
        """Создание пары токенов (access + refresh)"""
        token_data = {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role,
        }

        access_token = create_access_token(token_data)
        refresh_payload = {**token_data, "jti": uuid4().hex}
        refresh_token = create_refresh_token(refresh_payload)

        expires_at = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        db.add(RefreshToken(
            user_id=user.id,
            token=refresh_token,
            expires_at=expires_at,
        ))
        db.commit()

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }

    @staticmethod
    def refresh_access_token(db: Session, refresh_token: str) -> dict:
        """Обновление access токена по refresh токену с ротацией refresh токена"""
        db_token = db.query(RefreshToken).filter(
            RefreshToken.token == refresh_token
        ).first()

        if not db_token:
            raise ValueError("Неверный refresh токен")

        if db_token.expires_at < datetime.now(timezone.utc):
            db.delete(db_token)
            db.commit()
            raise ValueError("Refresh токен истек")

        payload = decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise ValueError("Неверный тип токена")

        user = db.query(User).filter(User.id == UUID(payload.get("sub"))).first()
        if not user or not user.is_active:
            raise ValueError("Пользователь не найден")

        token_data = {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role,
        }
        access_token = create_access_token(token_data)
        refresh_payload = {**token_data, "jti": uuid4().hex}
        new_refresh_token = create_refresh_token(refresh_payload)

        # Ротация: удаляем старый, сохраняем новый
        db.delete(db_token)
        new_expires_at = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        db.add(RefreshToken(
            user_id=user.id,
            token=new_refresh_token,
            expires_at=new_expires_at,
        ))
        db.commit()

        return {
            "access_token": access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer",
        }

    @staticmethod
    def revoke_all_user_refresh_tokens(db: Session, user_id) -> None:
        """Отзыв всех refresh токенов пользователя (logout)"""
        db.query(RefreshToken).filter(RefreshToken.user_id == user_id).delete()
        db.commit()

    @staticmethod
    def get_user_by_id(db: Session, user_id: UUID) -> User:
        """Получение пользователя по ID"""
        return db.query(User).filter(User.id == user_id).first()

    @staticmethod
    def revoke_refresh_token(db: Session, refresh_token: str) -> None:
        """Отзыв одного refresh токена"""
        db_token = db.query(RefreshToken).filter(
            RefreshToken.token == refresh_token
        ).first()
        if db_token:
            db.delete(db_token)
            db.commit()
