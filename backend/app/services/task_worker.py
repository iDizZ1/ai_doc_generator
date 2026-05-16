# backend/app/services/task_worker.py
"""
Оптимизированный воркер для анализа репозиториев.
Использует новые анализаторы с минимальным потреблением памяти.
"""

import gc
import logging
from datetime import datetime
from uuid import UUID
from pathlib import Path
from typing import Optional

from app.database.connection import SessionLocal
from app.models.user import AnalysisJob, Repository, Documentation
from app.services.ai_service import AIService
from app.services.github_service import GitHubService
from app.services.analyzers import OptimizedRepositoryAnalyzer, AnalysisConfig

logger = logging.getLogger(__name__)


class TaskWorker:
    """
    Воркер для анализа репозиториев.

    """
    
    def __init__(self, low_memory_mode: bool = True):
        """
        Args:
            low_memory_mode: Включить режим экономии памяти для слабых машин
        """
        self.github_service = GitHubService()
        self.low_memory_mode = low_memory_mode
        
        # Конфигурация для слабых машин
        if low_memory_mode:
            self.analysis_config = AnalysisConfig(
                max_files=2000,
                max_file_size_kb=128,
                max_key_file_size_kb=50,
                max_content_length=3000,
                max_key_files=8,
                max_workers=1,
                gc_after_analysis=True
            )
        else:
            self.analysis_config = AnalysisConfig()
        
        self._analyzer: Optional[OptimizedRepositoryAnalyzer] = None
    
    @property
    def analyzer(self) -> OptimizedRepositoryAnalyzer:
        """Инициализация анализатора"""
        if self._analyzer is None:
            self._analyzer = OptimizedRepositoryAnalyzer(self.analysis_config)
        return self._analyzer
    
    def _update_job_progress(self, db, job: AnalysisJob, progress: int, status: Optional[str] = None):
        """Обновляет прогресс задачи"""
        job.progress = progress
        if status:
            job.status = status
        db.commit()
        logger.info(f"Progress: {progress}%")
    
    def _cleanup_memory(self):
        """Принудительная очистка памяти"""
        if self.low_memory_mode:
            gc.collect()
    
    def _fail_job(self, db, job: AnalysisJob, error_message: str):
        """Помечает задачу как неуспешную"""
        try:
            job.status = "failed"
            job.error_message = error_message
            job.progress = 100
            job.completed_at = datetime.utcnow()
            db.commit()
            logger.info(f"Job marked as failed: {error_message}")
        except Exception as e:
            logger.error(f"Error marking job as failed: {e}")
    
    def analyze_repository_sync(self, repository_id: UUID, analysis_job_id: UUID) -> bool:
        """
        Синхронный анализ репозитория.
        """
        logger.info("=" * 70)
        logger.info(f"STARTING OPTIMIZED ANALYSIS: {analysis_job_id}")
        logger.info("=" * 70)
        
        db = SessionLocal()
        repo_path: Optional[Path] = None
        
        try:
            # ============================================
            # STAGE 1: Инициализация (0-5%)
            # ============================================
            logger.info("[STAGE 1] Initializing...")
            
            job = db.query(AnalysisJob).filter(
                AnalysisJob.id == analysis_job_id
            ).first()
            
            repo = db.query(Repository).filter(
                Repository.id == repository_id
            ).first()
            
            if not job or not repo:
                logger.error("Job or Repository not found")
                return False
            
            job.status = "processing"
            job.started_at = datetime.utcnow()
            self._update_job_progress(db, job, 5)
            
            logger.info(f"OK Repository: {repo.name}")
            logger.info(f"OK URL: {repo.url}")
            
            # ============================================
            # STAGE 2: Клонирование репозитория (5-20%)
            # ============================================
            logger.info("[STAGE 2] Cloning repository...")
            self._update_job_progress(db, job, 10)
            
            try:
                repo_path = self.github_service.clone_repository(repo.url)
                logger.info(f"OK Cloned to: {repo_path}")
                self._update_job_progress(db, job, 20)
                
            except Exception as e:
                logger.error(f"ERROR CLONE: {e}", exc_info=True)
                self._fail_job(db, job, f"Clone error: {str(e)[:200]}")
                return False
            
            # ============================================
            # STAGE 3: Метаданные GitHub (20-25%)
            # ============================================
            logger.info("[STAGE 3] Fetching GitHub metadata...")
            
            try:
                metadata = self.github_service.get_repository_metadata(repo.url)
                logger.info(f"OK Metadata: {metadata.get('name')}")
                self._update_job_progress(db, job, 25)
                self._cleanup_memory()
                
            except Exception as e:
                logger.warning(f"Metadata error: {e}")
                metadata = {'name': repo.name, 'description': repo.description}
            
            # ============================================
            # STAGE 4: ПАРАЛЛЕЛЬНЫЙ анализ (25-70%)
            # ============================================
            logger.info("[STAGE 4] Running PARALLEL analysis...")
            self._update_job_progress(db, job, 30)
            
            try:
                # Используем анализатор
                analysis_result = self.analyzer.analyze(repo_path, metadata)
                
                logger.info(f"OK Analysis complete:")
                logger.info(f"   Files: {analysis_result.total_files}")
                logger.info(f"   Lines: {analysis_result.total_lines}")
                logger.info(f"   Language: {analysis_result.primary_language}")
                logger.info(f"   Time: {analysis_result.analysis_time_ms}ms")
                
                project_structure = {
                    'file_count': analysis_result.total_files,
                    'languages': analysis_result.languages,
                    'root': str(repo_path)
                }
                languages = analysis_result.languages
                key_files = analysis_result.key_files
                file_count = analysis_result.total_files
                
                # Добавляем контекст для AI промпта
                metadata['frameworks'] = analysis_result.frameworks
                metadata['build_systems'] = analysis_result.build_systems
                metadata['dependencies'] = analysis_result.dependencies
                
                self._update_job_progress(db, job, 70)
                self._cleanup_memory()
                
            except Exception as e:
                logger.error(f"ERROR ANALYSIS: {e}", exc_info=True)
                self._fail_job(db, job, f"Analysis error: {str(e)[:200]}")
                return False
            
            # ============================================
            # STAGE 5: AI генерация (70-90%) - с контекстом и кэшем!
            # ============================================
            logger.info("[STAGE 5] AI documentation with full context...")
            self._update_job_progress(db, job, 75)
            
            try:
                doc_data = AIService.generate_project_documentation(
                    project_structure=project_structure,
                    key_files=key_files,
                    metadata=metadata,
                    languages=languages
                )
                
                # Проверяем что doc_data - валидный словарь
                if doc_data is None or not isinstance(doc_data, dict):
                    logger.warning("AI вернул None - используем fallback")
                    doc_data = {
                        "summary": metadata.get('description', 'Документация проекта')[:200],
                        "full_documentation": f"# {metadata.get('name', 'Project')}\n\n{metadata.get('description', 'Описание недоступно')}"
                    }
                
                # Гарантируем наличие обязательных полей
                if 'summary' not in doc_data:
                    doc_data['summary'] = metadata.get('description', 'Документация проекта')[:200]
                if 'full_documentation' not in doc_data:
                    doc_data['full_documentation'] = f"# {metadata.get('name', 'Project')}"
                
                logger.info(f"OK Documentation generated")
                logger.info(f"   Summary: {len(doc_data.get('summary', ''))} chars")
                
                self._update_job_progress(db, job, 90)
                self._cleanup_memory()
                
            except Exception as e:
                logger.error(f"ERROR AI: {e}", exc_info=True)
                # Fallback документация вместо fail
                doc_data = {
                    "summary": metadata.get('description', 'Документация проекта')[:200],
                    "full_documentation": f"# {metadata.get('name', 'Project')}\n\n{metadata.get('description', 'Анализ завершён, но AI недоступен.')}"
                }
                logger.info("Using fallback documentation due to AI error")
            
            # ============================================
            # STAGE 6: Сохранение (90-100%)
            # ============================================
            logger.info("[STAGE 6] Saving results...")
            self._update_job_progress(db, job, 95)
            
            try:
                db.query(Documentation).filter(
                    Documentation.repository_id == repository_id,
                    Documentation.is_latest == True
                ).update({'is_latest': False}, synchronize_session=False)
                
                # Создаём новую документацию
                # Гарантируем что key_files - словарь, а не список
                if not isinstance(key_files, dict):
                    key_files = {}
                
                documentation = Documentation(
                    repository_id=repository_id,
                    analysis_job_id=analysis_job_id,
                    title=metadata.get('name', 'Documentation')[:200],
                    summary=doc_data['summary'][:1000],
                    full_documentation=doc_data['full_documentation'][:15000],
                    structure={
                        'file_count': analysis_result.total_files,
                        'total_lines': analysis_result.total_lines,
                        'root_dirs': analysis_result.structure.get('root_directories', []),
                        'detected_structure': analysis_result.structure.get('detected_structure', {}),
                        'frameworks': analysis_result.frameworks,
                        'build_systems': analysis_result.build_systems
                    },
                    languages=languages if isinstance(languages, dict) else {},
                    key_files=key_files,  # Гарантированно словарь
                    files_analyzed=file_count,
                    is_latest=True
                )
                
                db.add(documentation)
                logger.info(f"OK Documentation object created")
                
                # Обновляем метаданные репозитория
                repo.language = analysis_result.primary_language or metadata.get('language')
                desc = metadata.get('description', repo.description)
                repo.description = desc[:500] if desc else repo.description
                repo.stars = metadata.get('stars', 0)
                repo.forks = metadata.get('forks', 0)
                repo.last_analyzed_at = datetime.utcnow()
                
                logger.info(f"OK Repository metadata updated")
                
                # Завершаем задачу
                job.progress = 100
                job.status = "completed"
                job.completed_at = datetime.utcnow()
                
                db.commit()
                
                logger.info("=" * 70)
                logger.info("ANALYSIS SUCCESSFULLY COMPLETED!")
                logger.info(f"   Documentation ID: {documentation.id}")
                logger.info("=" * 70)
                
                return True
                
            except Exception as e:
                logger.error(f"ERROR SAVE: {e}", exc_info=True)
                db.rollback()
                self._fail_job(db, job, f"Save error: {str(e)[:200]}")
                return False
        
        except Exception as e:
            logger.error(f"CRITICAL ERROR: {e}", exc_info=True)
            
            try:
                job = db.query(AnalysisJob).filter(
                    AnalysisJob.id == analysis_job_id
                ).first()
                
                if job:
                    self._fail_job(db, job, f"Critical error: {str(e)[:200]}")
            except:
                pass
            
            return False
        
        finally:
            # Очистка ресурсов
            if repo_path:
                try:
                    logger.info("Cleaning up repository files...")
                    self.github_service.cleanup_repository(repo_path)
                    logger.info("OK Repository cleaned")
                except Exception as e:
                    logger.warning(f"Cleanup error: {e}")
            
            try:
                db.close()
                logger.info("OK Database session closed")
            except Exception as e:
                logger.error(f"ERROR closing database: {e}")
            
            self._cleanup_memory()
            logger.info("Thread finished")
    
    def cleanup(self):
        """Очистка ресурсов воркера"""
        if self._analyzer:
            self._analyzer.cleanup()
            self._analyzer = None
        gc.collect()


# Глобальный экземпляр (singleton) с режимом экономии памяти
task_worker = TaskWorker(low_memory_mode=True)