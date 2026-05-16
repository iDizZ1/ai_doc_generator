# app/routers/auth.py
import logging
from typing import Optional

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas.user import Token, UserCreate, UserLogin, UserResponse
from app.services.auth_service import AuthService

router = APIRouter()
logger = logging.getLogger(__name__)

_COOKIE_NAME = "refresh_token"
_COOKIE_MAX_AGE = settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
# Ограничиваем cookie только auth-маршрутами — браузер не отправит её на /repositories/, /admin/, и т.д.
_COOKIE_PATH = "/api/v1/auth"


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.AUTH_COOKIE_SECURE,
        max_age=_COOKIE_MAX_AGE,
        path=_COOKIE_PATH,
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(key=_COOKIE_NAME, path=_COOKIE_PATH)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: Session = Depends(get_db),
):
    """
    Регистрация нового пользователя.
    - **email**: валидный email адрес
    - **password**: минимум 8 символов
    - **full_name**: полное имя пользователя
    """
    try:
        user = AuthService.create_user(db, user_data)
        return user
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/login", response_model=Token)
async def login(
    credentials: UserLogin,
    response: Response,
    db: Session = Depends(get_db),
):
    """
    Вход в систему.
    Возвращает access_token в теле ответа.
    Refresh_token устанавливается сервером как HttpOnly cookie — JS-код его не видит.
    """
    user = AuthService.authenticate_user(db, credentials.email, credentials.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )

    tokens = AuthService.create_tokens(db, user)
    _set_refresh_cookie(response, tokens["refresh_token"])
    logger.info("User login successful", extra={"user_id": str(user.id)})
    return {"access_token": tokens["access_token"], "token_type": "bearer"}


@router.post("/refresh", response_model=Token)
async def refresh_token(
    response: Response,
    db: Session = Depends(get_db),
    refresh_token: Optional[str] = Cookie(default=None),
):
    """
    Обновление access_token.
    Требует действующий refresh_token в HttpOnly cookie.
    Выдаёт новый access_token и ротирует refresh_token (новая cookie).
    """
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Сессия истекла — выполните вход заново",
        )
    try:
        result = AuthService.refresh_access_token(db, refresh_token)
        _set_refresh_cookie(response, result["refresh_token"])
        logger.info("Token refreshed")
        return {"access_token": result["access_token"], "token_type": "bearer"}
    except ValueError as e:
        _clear_refresh_cookie(response)
        logger.warning("Token refresh failed", extra={"reason": str(e)})
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
):
    """Получение информации о текущем пользователе. Требует access_token."""
    return current_user


@router.post("/logout")
async def logout(
    response: Response,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Выход из системы. Отзывает все refresh-сессии и удаляет cookie."""
    AuthService.revoke_all_user_refresh_tokens(db, current_user.id)
    _clear_refresh_cookie(response)
    logger.info("User logout", extra={"user_id": str(current_user.id)})
    return {"message": "Успешный выход"}
