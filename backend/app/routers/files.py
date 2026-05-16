import os
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import require_roles
from app.database.connection import get_db
from app.models.user import Repository, RepositoryFile, User, UserRole
from app.schemas.file import PresignedDownloadResponse, RepositoryFileResponse, UploadResponse
from app.services.storage_service import StorageService

router = APIRouter()


def _get_user_repository_or_404(db: Session, repository_id: UUID, user: User) -> Repository:
    query = db.query(Repository).filter(Repository.id == repository_id)
    if user.role != UserRole.ADMIN:
        query = query.filter(Repository.user_id == user.id)

    repository = query.first()
    if not repository:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Репозиторий не найден")

    return repository


@router.post(
    "/repositories/{repository_id}/files",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_repository_file(
    repository_id: UUID,
    uploaded_file: UploadFile = File(...),
    current_user: User = Depends(require_roles("user", "admin")),
    db: Session = Depends(get_db),
):
    repository = _get_user_repository_or_404(db, repository_id, current_user)

    allowed_content_types = StorageService.get_allowed_content_types()
    if uploaded_file.content_type not in allowed_content_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Недопустимый тип файла. Разрешены: {', '.join(sorted(allowed_content_types))}",
        )

    file_content = await uploaded_file.read()
    max_size = settings.FILE_MAX_SIZE_MB * 1024 * 1024
    if len(file_content) > max_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Файл слишком большой. Максимум: {settings.FILE_MAX_SIZE_MB} MB",
        )

    extension = os.path.splitext(uploaded_file.filename or "")[1]
    storage_key = f"repositories/{repository.id}/{uuid4()}{extension}"

    try:
        StorageService.upload_file_bytes(
            content=file_content,
            storage_key=storage_key,
            content_type=uploaded_file.content_type or "application/octet-stream",
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Не удалось загрузить файл в объектное хранилище",
        )

    db_file = RepositoryFile(
        repository_id=repository.id,
        owner_id=current_user.id,
        original_filename=uploaded_file.filename or "unnamed-file",
        content_type=uploaded_file.content_type or "application/octet-stream",
        size_bytes=len(file_content),
        storage_key=storage_key,
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)

    return {"file": db_file}


@router.get("/repositories/{repository_id}/files", response_model=list[RepositoryFileResponse])
async def list_repository_files(
    repository_id: UUID,
    current_user: User = Depends(require_roles("user", "admin")),
    db: Session = Depends(get_db),
):
    repository = _get_user_repository_or_404(db, repository_id, current_user)
    files = (
        db.query(RepositoryFile)
        .filter(RepositoryFile.repository_id == repository.id)
        .order_by(RepositoryFile.created_at.desc())
        .all()
    )
    return files


@router.get(
    "/repositories/{repository_id}/files/{file_id}/download",
    response_model=PresignedDownloadResponse,
)
async def get_file_download_url(
    repository_id: UUID,
    file_id: UUID,
    current_user: User = Depends(require_roles("user", "admin")),
    db: Session = Depends(get_db),
):
    repository = _get_user_repository_or_404(db, repository_id, current_user)
    db_file = (
        db.query(RepositoryFile)
        .filter(
            RepositoryFile.id == file_id,
            RepositoryFile.repository_id == repository.id,
        )
        .first()
    )
    if not db_file:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Файл не найден")

    try:
        url = StorageService.get_presigned_download_url(db_file.storage_key)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Не удалось сформировать ссылку для скачивания",
        )

    return {
        "file_id": db_file.id,
        "download_url": url,
        "expires_in_seconds": settings.S3_PRESIGNED_URL_EXPIRE_SECONDS,
    }


@router.delete("/repositories/{repository_id}/files/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_repository_file(
    repository_id: UUID,
    file_id: UUID,
    current_user: User = Depends(require_roles("user", "admin")),
    db: Session = Depends(get_db),
):
    repository = _get_user_repository_or_404(db, repository_id, current_user)
    db_file = (
        db.query(RepositoryFile)
        .filter(
            RepositoryFile.id == file_id,
            RepositoryFile.repository_id == repository.id,
        )
        .first()
    )
    if not db_file:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Файл не найден")

    try:
        StorageService.delete_file(db_file.storage_key)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Не удалось удалить файл из объектного хранилища",
        )

    db.delete(db_file)
    db.commit()
    return None
