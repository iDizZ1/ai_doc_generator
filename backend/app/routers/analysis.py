# backend/app/routers/analysis.py 

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session, joinedload
from uuid import UUID
import logging

from app.database.connection import get_db
from app.schemas.analysis import AnalysisJobResponse, AnalysisRequest, DocumentationResponse
from app.core.dependencies import require_roles
from app.models.user import AnalysisJob, Repository, Documentation, User
from app.services.task_worker import task_worker

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/analyze", response_model=AnalysisJobResponse, status_code=status.HTTP_201_CREATED)
async def start_analysis(
    request: AnalysisRequest,
    current_user: User = Depends(require_roles("user", "admin")),
    db: Session = Depends(get_db),
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    """Начать анализ репозитория"""
    logger.info(f"Запрос анализа: repo_id={request.repository_id}")
    
    # ПРОВЕРКА: Репозиторий существует и принадлежит пользователю
    repository = db.query(Repository).filter(
        Repository.id == request.repository_id,
        Repository.user_id == current_user.id
    ).first()
    
    if not repository:
        logger.warning(f"Репо не найден: {request.repository_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Репозиторий не найден"
        )
    
    logger.info(f"Репо найден: {repository.name}")
    
    # ПРОВЕРКА: Нет активного анализа
    existing_job = db.query(AnalysisJob).filter(
        AnalysisJob.repository_id == repository.id,
        AnalysisJob.status.in_(["pending", "processing"])
    ).first()
    
    if existing_job:
        logger.warning(f"Анализ уже запущен: {existing_job.id}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Анализ этого репозитория уже в процессе"
        )
    
    # СОЗДАНИЕ: Новая задача анализа
    analysis_job = AnalysisJob(
        repository_id=repository.id,
        status="pending",
        progress=0
    )
    
    db.add(analysis_job)
    db.commit()
    db.refresh(analysis_job)
    
    logger.info(f"Job создан: {analysis_job.id}")
    
    # ЗАПУСК: Анализ в фоновом потоке
    background_tasks.add_task(
        task_worker.analyze_repository_sync,
        repository.id,
        analysis_job.id
    )
    
    logger.info(f"Анализ запущен в фоне")
    
    return analysis_job


@router.get("/analyze/{job_id}", response_model=AnalysisJobResponse)
async def get_analysis_status(
    job_id: UUID,
    current_user: User = Depends(require_roles("user", "admin")),
    db: Session = Depends(get_db)
):
    
    job = db.query(AnalysisJob).options(
        joinedload(AnalysisJob.repository).joinedload(Repository.user)
    ).filter(AnalysisJob.id == job_id).first()
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Задача анализа не найдена"
        )
    
    # ПРОВЕРКА: Доступ 
    if job.repository.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет доступа к этой задаче"
        )
    
    logger.debug(f"Status: {job.status}, Progress: {job.progress}%")
    
    return job


@router.get("/documentation/{repo_id}", response_model=DocumentationResponse)
async def get_documentation(
    repo_id: UUID,
    current_user: User = Depends(require_roles("user", "admin")),
    db: Session = Depends(get_db)
):
    """Получить документацию """
    
    # Проверяем доступ одним запросом
    repo = db.query(Repository).filter(
        Repository.id == repo_id,
        Repository.user_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Репозиторий не найден"
        )
    
    # Получаем документацию сразу
    doc = db.query(Documentation).filter(
        Documentation.repository_id == repo_id
    ).order_by(Documentation.created_at.desc()).first()
    
    if not doc:
        logger.info(f"Документация не создана для {repo_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Документация еще не создана. Запустите анализ."
        )
    
    logger.info(f"Документация найдена: {doc.title}")
    
    return doc