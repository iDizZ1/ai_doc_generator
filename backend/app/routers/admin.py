from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_admin
from app.database.connection import get_db
from app.models.user import Repository, User, UserRole
from app.schemas.admin import (
    AdminActionResponse,
    AdminUserResponse,
    RoleUpdateRequest,
    UserActivationRequest,
)

router = APIRouter()


@router.get("/users", response_model=list[AdminUserResponse])
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Список пользователей (только для администратора)."""
    return db.query(User).order_by(User.created_at.desc()).offset(skip).limit(limit).all()


@router.patch("/users/{user_id}/role", response_model=AdminUserResponse)
async def update_user_role(
    user_id: UUID,
    payload: RoleUpdateRequest,
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Изменение роли пользователя (только для администратора)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден")

    if user.id == current_admin.id and payload.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя снять роль администратора у самого себя",
        )

    user.role = payload.role

    db.commit()
    db.refresh(user)
    return user


@router.patch("/users/{user_id}/activation", response_model=AdminUserResponse)
async def update_user_activation(
    user_id: UUID,
    payload: UserActivationRequest,
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Активация или деактивация пользователя (только для администратора)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден")

    if user.id == current_admin.id and not payload.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя деактивировать самого себя",
        )

    user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    return user


@router.delete("/repositories/{repository_id}", response_model=AdminActionResponse)
async def admin_delete_repository(
    repository_id: UUID,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Удаление любого репозитория администратором."""
    repository = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repository:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Репозиторий не найден")

    db.delete(repository)
    db.commit()
    return AdminActionResponse(message="Репозиторий удален")
