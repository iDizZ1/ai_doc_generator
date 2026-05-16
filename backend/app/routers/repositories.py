# backend/app/routers/repositories.py
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List
from datetime import datetime

from app.database.connection import get_db
from app.schemas.repository import (
    RepositoryCreate, 
    RepositoryUpdate, 
    RepositoryResponse,
    RepositoryListResponse
)
from app.services.repository_service import RepositoryService
from app.core.dependencies import require_roles
from app.models.user import User

router = APIRouter()


@router.post(
    "/", 
    response_model=RepositoryResponse, 
    status_code=status.HTTP_201_CREATED
)
async def create_repository(
    repository_data: RepositoryCreate,
    current_user: User = Depends(require_roles("user", "admin")),
    db: Session = Depends(get_db)
):
    """
    Создание нового репозитория
    
    - **name**: название репозитория
    - **url**: GitHub URL (формат: https://github.com/username/repo)
    - **description**: описание (опционально)
    - **language**: основной язык (опционально)
    """
    try:
        repository = RepositoryService.create_repository(
            db, 
            current_user.id, 
            repository_data
        )
        return repository
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/", response_model=RepositoryListResponse)
async def get_repositories(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    language: str | None = Query(None, max_length=100),
    search: str | None = Query(None, min_length=1, max_length=255),
    sort_by: str = Query("created_at", pattern="^(created_at|updated_at|name|language)$"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$"),
    created_from: datetime | None = Query(None),
    created_to: datetime | None = Query(None),
    current_user: User = Depends(require_roles("user", "admin")),
    db: Session = Depends(get_db)
):
    """
    Получение списка репозиториев текущего пользователя
    
    - **page / page_size**: постраничная навигация
    - **search**: поиск по name/description/url
    - **language**: фильтрация по языку
    - **sort_by / sort_order**: сортировка
    - **created_from / created_to**: диапазон дат создания
    """
    if created_from and created_to and created_from > created_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="created_from не может быть больше created_to"
        )

    skip = (page - 1) * page_size

    repositories = RepositoryService.get_user_repositories(
        db, 
        current_user.id,
        skip=skip,
        limit=page_size,
        language=language,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
        created_from=created_from,
        created_to=created_to,
    )
    total = RepositoryService.count_user_repositories(
        db,
        current_user.id,
        language=language,
        search=search,
        created_from=created_from,
        created_to=created_to,
    )
    total_pages = (total + page_size - 1) // page_size if total else 0
    
    return {
        "repositories": repositories,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


@router.get("/{repository_id}", response_model=RepositoryResponse)
async def get_repository(
    repository_id: UUID,
    current_user: User = Depends(require_roles("user", "admin")),
    db: Session = Depends(get_db)
):
    """
    Получение одного репозитория по ID
    """
    repository = RepositoryService.get_repository_by_id(
        db, 
        repository_id, 
        current_user.id
    )
    
    if not repository:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Репозиторий не найден"
        )
    
    return repository


@router.put("/{repository_id}", response_model=RepositoryResponse)
async def update_repository(
    repository_id: UUID,
    update_data: RepositoryUpdate,
    current_user: User = Depends(require_roles("user", "admin")),
    db: Session = Depends(get_db)
):
    """
    Обновление репозитория
    """
    repository = RepositoryService.update_repository(
        db,
        repository_id,
        current_user.id,
        update_data
    )
    
    if not repository:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Репозиторий не найден"
        )
    
    return repository


@router.delete("/{repository_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_repository(
    repository_id: UUID,
    current_user: User = Depends(require_roles("user", "admin")),
    db: Session = Depends(get_db)
):
    """
    Удаление репозитория
    """
    success = RepositoryService.delete_repository(
        db,
        repository_id,
        current_user.id
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Репозиторий не найден"
        )
    
    return None
