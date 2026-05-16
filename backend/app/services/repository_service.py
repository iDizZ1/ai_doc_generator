# backend/app/services/repository_service.py
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import and_, exists
from uuid import UUID
from typing import List, Optional, Literal
from app.models.user import Repository
from app.schemas.repository import RepositoryCreate, RepositoryUpdate
import re
from datetime import datetime

class RepositoryService:
    """Сервис для работы с репозиториями - оптимизированная версия"""
    
    @staticmethod
    def validate_github_url(url: str) -> bool:
        """
        Валидация GitHub URL
        """
        github_pattern = r'^https?://github\.com/[\w-]+/[\w.-]+/?$'
        return bool(re.match(github_pattern, url))
    
    @staticmethod
    def create_repository(
        db: Session, 
        user_id: UUID, 
        repository_data: RepositoryCreate
    ) -> Repository:
        """
        Создание нового репозитория 
        """
        # Валидация URL
        if not RepositoryService.validate_github_url(repository_data.url):
            raise ValueError(
                "Некорректный URL. Используйте формат: https://github.com/username/repo"
            )
        
        exists_query = db.query(
            exists().where(
                and_(
                    Repository.user_id == user_id,
                    Repository.url == repository_data.url
                )
            )
        ).scalar()
        
        if exists_query:
            raise ValueError("Этот репозиторий уже добавлен")
        
        # Создаем репозиторий
        db_repository = Repository(
            user_id=user_id,
            name=repository_data.name,
            url=repository_data.url,
            description=repository_data.description,
            language=repository_data.language
        )
        
        try:
            db.add(db_repository)
            db.commit()
            db.refresh(db_repository)
            return db_repository
        except IntegrityError as e:
            db.rollback()
            raise ValueError(f"Ошибка при создании репозитория: {str(e)}")
    
    @staticmethod
    def get_user_repositories(
        db: Session,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        language: Optional[str] = None,
        search: Optional[str] = None,
        sort_by: Literal["created_at", "updated_at", "name", "language"] = "created_at",
        sort_order: Literal["asc", "desc"] = "desc",
        created_from: Optional[datetime] = None,
        created_to: Optional[datetime] = None,
    ) -> List[Repository]:
        """
        Получение списка репозиториев пользователя 
        Использует индексы и фильтрацию по языку
        """
        query = db.query(Repository).filter(Repository.user_id == user_id)
        
        # фильтрация по языку
        if language:
            query = query.filter(Repository.language == language)

        # Поиск по ключевым полям
        if search:
            search_pattern = f"%{search.strip()}%"
            query = query.filter(
                (Repository.name.ilike(search_pattern)) |
                (Repository.description.ilike(search_pattern)) |
                (Repository.url.ilike(search_pattern))
            )

        # Фильтрация по диапазону даты создания
        if created_from:
            query = query.filter(Repository.created_at >= created_from)
        if created_to:
            query = query.filter(Repository.created_at <= created_to)

        sort_column = {
            "created_at": Repository.created_at,
            "updated_at": Repository.updated_at,
            "name": Repository.name,
            "language": Repository.language,
        }[sort_by]

        if sort_order == "asc":
            query = query.order_by(sort_column.asc())
        else:
            query = query.order_by(sort_column.desc())

        return query.offset(skip).limit(limit).all()
    
    @staticmethod
    def get_repository_by_id(
        db: Session, 
        repository_id: UUID, 
        user_id: UUID
    ) -> Optional[Repository]:
        """
        Получение репозитория по ID (с проверкой владельца)
        """
        return db.query(Repository).filter(
            and_(
                Repository.id == repository_id,
                Repository.user_id == user_id
            )
        ).first()
    
    @staticmethod
    def get_repository_by_url(
        db: Session,
        user_id: UUID,
        url: str
    ) -> Optional[Repository]:
        """
        Получение репозитория по URL 
        """
        return db.query(Repository).filter(
            and_(
                Repository.user_id == user_id,
                Repository.url == url
            )
        ).first()
    
    @staticmethod
    def update_repository(
        db: Session,
        repository_id: UUID,
        user_id: UUID,
        update_data: RepositoryUpdate
    ) -> Optional[Repository]:
        """
        Обновление репозитория 
        """
        repository = RepositoryService.get_repository_by_id(
            db, repository_id, user_id
        )
        
        if not repository:
            return None
        
        # Обновляем только переданные поля
        update_dict = update_data.model_dump(exclude_unset=True)
        
        for field, value in update_dict.items():
            setattr(repository, field, value)
        
        try:
            db.commit()
            db.refresh(repository)
            return repository
        except IntegrityError:
            db.rollback()
            raise ValueError("Ошибка при обновлении репозитория")
    
    @staticmethod
    def delete_repository(
        db: Session,
        repository_id: UUID,
        user_id: UUID
    ) -> bool:
        """
        Удаление репозитория 
        """
        # Используем delete напрямую для лучшей производительности
        result = db.query(Repository).filter(
            and_(
                Repository.id == repository_id,
                Repository.user_id == user_id
            )
        ).delete(synchronize_session=False)
        
        db.commit()
        return result > 0
    
    @staticmethod
    def count_user_repositories(
        db: Session,
        user_id: UUID,
        language: Optional[str] = None,
        search: Optional[str] = None,
        created_from: Optional[datetime] = None,
        created_to: Optional[datetime] = None,
    ) -> int:
        """
        Подсчет количества репозиториев пользователя 
        """
        from sqlalchemy import func
        query = db.query(func.count(Repository.id)).filter(Repository.user_id == user_id)

        if language:
            query = query.filter(Repository.language == language)

        if search:
            search_pattern = f"%{search.strip()}%"
            query = query.filter(
                (Repository.name.ilike(search_pattern)) |
                (Repository.description.ilike(search_pattern)) |
                (Repository.url.ilike(search_pattern))
            )

        if created_from:
            query = query.filter(Repository.created_at >= created_from)
        if created_to:
            query = query.filter(Repository.created_at <= created_to)

        return query.scalar() or 0
    
    @staticmethod
    def get_repositories_stats(db: Session, user_id: UUID) -> dict:
        """
        Получение статистики по репозиториям пользователя
        GROUP BY
        """
        from sqlalchemy import func
        
        # Количество по языкам
        language_stats = db.query(
            Repository.language,
            func.count(Repository.id).label('count')
        ).filter(
            Repository.user_id == user_id
        ).group_by(
            Repository.language
        ).all()
        
        return {
            'by_language': {lang or 'Unknown': count for lang, count in language_stats},
            'total': sum(count for _, count in language_stats)
        }
