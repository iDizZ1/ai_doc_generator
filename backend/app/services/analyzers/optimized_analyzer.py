# backend/app/services/analyzers/optimized_analyzer.py
"""
Оптимизированный анализатор репозиториев.
Объединяет все анализаторы.
"""

import gc
import os
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

from .language_detector import LanguageDetector, DetectionResult
from .python_analyzer import PythonDependencyAnalyzer, PythonProjectInfo
from .java_analyzer import JavaDependencyAnalyzer, JavaProjectInfo

logger = logging.getLogger(__name__)


@dataclass
class AnalysisConfig:
    """Конфигурация анализа"""
    
    # Лимиты файлов
    max_files: int = 1500  # Меньше файлов = быстрее (было 3000)
    max_file_size_kb: int = 128  # Меньше размер (было 256)
    max_key_file_size_kb: int = 50  # Меньше для ключевых файлов (было 100)
    
    # Лимиты памяти
    max_content_length: int = 2000  # Меньше контента (было 5000)
    max_key_files: int = 6  # Меньше ключевых файлов (было 10)
    
    # Параллельность
    max_workers: int = 3  # Больше потоков для параллельности
    
    # Timeout
    analysis_timeout: int = 60  # Меньше таймаут (было 120)
    
    # GC
    gc_after_analysis: bool = True  # Принудительная сборка мусора после анализа


@dataclass
class FullAnalysisResult:
    """Полный результат анализа репозитория"""
    # Основная информация
    name: str
    description: Optional[str] = None
    
    # Языки
    primary_language: str = "Unknown"
    languages: Dict[str, Any] = field(default_factory=dict)
    total_files: int = 0
    total_lines: int = 0
    
    # Фреймворки и инструменты
    frameworks: List[str] = field(default_factory=list)
    build_systems: List[str] = field(default_factory=list)
    
    # Зависимости (специфичные для языка)
    dependencies: Dict[str, Any] = field(default_factory=dict)
    
    # Ключевые файлы
    key_files: Dict[str, str] = field(default_factory=dict)
    
    # Структура проекта
    structure: Dict[str, Any] = field(default_factory=dict)
    
    # Метрики анализа
    analysis_time_ms: int = 0
    memory_used_mb: float = 0.0


class OptimizedRepositoryAnalyzer:
    """
    Главный оптимизированный анализатор репозиториев.
    """
    
    # Ключевые файлы для разных типов проектов
    KEY_FILES = {
        'readme': ['README.md', 'README.txt', 'README', 'readme.md'],
        'python': ['requirements.txt', 'setup.py', 'pyproject.toml', 'Pipfile', 'setup.cfg'],
        'java': ['pom.xml', 'build.gradle', 'build.gradle.kts'],
        'javascript': ['package.json', 'package-lock.json', 'yarn.lock'],
        'docker': ['Dockerfile', 'docker-compose.yml', 'docker-compose.yaml'],
        'config': ['.env.example', '.gitignore', 'Makefile'],
        'docs': ['CONTRIBUTING.md', 'CHANGELOG.md', 'LICENSE'],
    }
    
    def __init__(self, config: Optional[AnalysisConfig] = None):
        self.config = config or AnalysisConfig()
        
        # Ленивая инициализация анализаторов
        self._language_detector: Optional[LanguageDetector] = None
        self._python_analyzer: Optional[PythonDependencyAnalyzer] = None
        self._java_analyzer: Optional[JavaDependencyAnalyzer] = None
        
        self._lock = threading.Lock()
    
    @property
    def language_detector(self) -> LanguageDetector:
        """Ленивая инициализация детектора языков"""
        if self._language_detector is None:
            self._language_detector = LanguageDetector(
                max_file_size_kb=self.config.max_file_size_kb,
                max_files=self.config.max_files
            )
        return self._language_detector
    
    @property
    def python_analyzer(self) -> PythonDependencyAnalyzer:
        """Ленивая инициализация Python анализатора"""
        if self._python_analyzer is None:
            self._python_analyzer = PythonDependencyAnalyzer()
        return self._python_analyzer
    
    @property
    def java_analyzer(self) -> JavaDependencyAnalyzer:
        """Ленивая инициализация Java анализатора"""
        if self._java_analyzer is None:
            self._java_analyzer = JavaDependencyAnalyzer()
        return self._java_analyzer
    
    def analyze(self, repo_path: Path, metadata: Optional[Dict] = None) -> FullAnalysisResult:
        """
        Главный метод анализа репозитория.
        ОПТИМИЗИРОВАН с параллельной обработкой
        """
        import time
        start_time = time.time()
        
        repo_path = Path(repo_path)
        logger.info(f"🔬 Начинаем ПАРАЛЛЕЛЬНЫЙ анализ: {repo_path}")
        
        result = FullAnalysisResult(
            name=metadata.get('name', repo_path.name) if metadata else repo_path.name,
            description=metadata.get('description') if metadata else None
        )
        
        try:
            # ПАРАЛЛЕЛЬНЫЙ АНАЛИЗ: запускаем все анализаторы одновременно
            with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
                # Задачи для параллельного выполнения
                futures = {
                    'languages': executor.submit(self._analyze_languages, repo_path),
                    'key_files': executor.submit(self._extract_key_files, repo_path),
                }
                
                # Ждём результат языков (нужен для зависимостей)
                lang_result = futures['languages'].result(timeout=self.config.analysis_timeout)
                
                result.primary_language = lang_result.primary_language
                result.languages = {
                    name: {
                        'files': stats.file_count,
                        'lines': stats.total_lines
                    }
                    for name, stats in lang_result.languages.items()
                }
                result.total_files = lang_result.total_files
                result.total_lines = lang_result.total_lines
                result.frameworks = lang_result.frameworks
                result.build_systems = lang_result.build_systems
                
                # Запускаем анализ зависимостей параллельно со структурой
                futures['deps'] = executor.submit(
                    self._analyze_dependencies, repo_path, lang_result.primary_language
                )
                futures['structure'] = executor.submit(
                    self._build_structure_summary, repo_path, lang_result
                )
                
                # Собираем все результаты
                result.key_files = futures['key_files'].result(timeout=30)
                result.dependencies = futures['deps'].result(timeout=30)
                result.structure = futures['structure'].result(timeout=30)
            
        except Exception as e:
            logger.error(f"Ошибка анализа: {e}", exc_info=True)
        
        finally:
            # Принудительная сборка мусора
            if self.config.gc_after_analysis:
                gc.collect()
        
        # Метрики
        result.analysis_time_ms = int((time.time() - start_time) * 1000)
        
        logger.info(f"✅ Параллельный анализ за {result.analysis_time_ms}ms")
        logger.info(f"   Файлов: {result.total_files}, Язык: {result.primary_language}")
        
        return result
    
    def _analyze_languages(self, repo_path: Path) -> DetectionResult:
        """Анализирует языки программирования"""
        return self.language_detector.detect_languages(repo_path)
    
    def _analyze_dependencies(
        self, 
        repo_path: Path, 
        primary_language: str
    ) -> Dict[str, Any]:
        """Анализирует зависимости по основному языку"""
        dependencies = {}
        
        try:
            if primary_language == 'Python':
                python_info = self.python_analyzer.analyze(repo_path)
                dependencies = self.python_analyzer.get_dependency_summary(python_info)
                
            elif primary_language == 'Java':
                java_info = self.java_analyzer.analyze(repo_path)
                dependencies = self.java_analyzer.get_dependency_summary(java_info)
                
            elif primary_language in ('JavaScript', 'TypeScript'):
                dependencies = self._analyze_npm_dependencies(repo_path)
                
        except Exception as e:
            logger.warning(f"Ошибка анализа зависимостей: {e}")
        
        return dependencies
    
    def _analyze_npm_dependencies(self, repo_path: Path) -> Dict[str, Any]:
        """Простой анализ npm зависимостей"""
        package_json = repo_path / 'package.json'
        
        if not package_json.exists():
            return {}
        
        try:
            import json
            
            # Ограничиваем размер
            if package_json.stat().st_size > self.config.max_key_file_size_kb * 1024:
                return {'error': 'package.json too large'}
            
            data = json.loads(package_json.read_text(errors='ignore'))
            
            deps = data.get('dependencies', {})
            dev_deps = data.get('devDependencies', {})
            
            # Определяем фреймворки
            frameworks = []
            if 'react' in deps:
                frameworks.append('React')
            if 'vue' in deps:
                frameworks.append('Vue')
            if '@angular/core' in deps:
                frameworks.append('Angular')
            if 'next' in deps:
                frameworks.append('Next.js')
            if 'express' in deps:
                frameworks.append('Express')
            if 'fastify' in deps:
                frameworks.append('Fastify')
            if 'nestjs' in deps or '@nestjs/core' in deps:
                frameworks.append('NestJS')
            
            return {
                'name': data.get('name'),
                'version': data.get('version'),
                'total_dependencies': len(deps),
                'dev_dependencies': len(dev_deps),
                'detected_frameworks': frameworks,
                'top_dependencies': list(deps.keys())[:20]
            }
            
        except Exception as e:
            logger.warning(f"Ошибка парсинга package.json: {e}")
            return {}
    
    def _extract_key_files(self, repo_path: Path) -> Dict[str, str]:
        """
        Извлекает содержимое ключевых файлов с лимитами.
        """
        key_files: Dict[str, str] = {}
        files_found = 0
        max_size = self.config.max_key_file_size_kb * 1024
        
        # Объединяем все категории файлов
        all_key_files = []
        for category_files in self.KEY_FILES.values():
            all_key_files.extend(category_files)
        
        # Убираем дубликаты
        all_key_files = list(dict.fromkeys(all_key_files))
        
        for file_name in all_key_files:
            if files_found >= self.config.max_key_files:
                break
            
            file_path = repo_path / file_name
            
            if not file_path.exists():
                continue
            
            try:
                # Проверяем размер
                if file_path.stat().st_size > max_size:
                    # Читаем только начало
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read(self.config.max_content_length)
                        content += "\n... (truncated)"
                else:
                    content = file_path.read_text(encoding='utf-8', errors='ignore')
                    content = content[:self.config.max_content_length]
                
                key_files[file_name] = content
                files_found += 1
                
            except (OSError, IOError) as e:
                logger.debug(f"Не удалось прочитать {file_name}: {e}")
        
        logger.info(f"📁 Извлечено {len(key_files)} ключевых файлов")
        # ГАРАНТИРУЕМ что возвращаем DICT, не список!
        return key_files if isinstance(key_files, dict) else {}
    
    def _build_structure_summary(
        self, 
        repo_path: Path, 
        lang_result: DetectionResult
    ) -> Dict[str, Any]:
        """
        Создаёт краткую сводку структуры проекта.
        """
        # Получаем топ-уровневые директории
        top_dirs = []
        try:
            for entry in os.scandir(repo_path):
                if entry.is_dir() and not entry.name.startswith('.'):
                    top_dirs.append(entry.name)
        except:
            pass
        
        # Типичные директории по назначению
        structure_hints = {
            'source': ['src', 'lib', 'app', 'source', 'main'],
            'tests': ['test', 'tests', 'spec', 'specs', '__tests__'],
            'docs': ['docs', 'doc', 'documentation'],
            'config': ['config', 'conf', 'settings'],
            'scripts': ['scripts', 'bin', 'tools'],
            'assets': ['assets', 'static', 'public', 'resources'],
        }
        
        detected_structure = {}
        for category, patterns in structure_hints.items():
            for dir_name in top_dirs:
                if dir_name.lower() in patterns:
                    detected_structure[category] = dir_name
                    break
        
        return {
            'root_directories': top_dirs[:15],  # Лимит
            'detected_structure': detected_structure,
            'file_count': lang_result.total_files,
            'languages_count': len(lang_result.languages),
            'top_languages': [
                {'name': name, 'files': stats.file_count}
                for name, stats in sorted(
                    lang_result.languages.items(),
                    key=lambda x: x[1].file_count,
                    reverse=True
                )[:5]
            ]
        }
    
    def get_ai_prompt_data(self, result: FullAnalysisResult) -> Dict[str, Any]:
        """
        Подготавливает данные для AI prompt (компактный формат).
        """
        # Компактное представление для AI
        return {
            'project': {
                'name': result.name,
                'description': result.description,
                'language': result.primary_language,
                'frameworks': result.frameworks,
                'build_systems': result.build_systems,
            },
            'stats': {
                'files': result.total_files,
                'lines': result.total_lines,
            },
            'languages': {
                name: data['files'] 
                for name, data in list(result.languages.items())[:5]
            },
            'dependencies': result.dependencies,
            'structure': result.structure.get('detected_structure', {}),
            'key_files': list(result.key_files.keys()),
        }
    
    def cleanup(self):
        """Очистка ресурсов анализатора"""
        self._language_detector = None
        self._python_analyzer = None
        self._java_analyzer = None
        gc.collect()


# Singleton для повторного использования
_analyzer_instance: Optional[OptimizedRepositoryAnalyzer] = None
_analyzer_lock = threading.Lock()


def get_analyzer(config: Optional[AnalysisConfig] = None) -> OptimizedRepositoryAnalyzer:
    """
    Получает глобальный экземпляр анализатора (singleton).
    Экономит память при повторных вызовах.
    """
    global _analyzer_instance
    
    with _analyzer_lock:
        if _analyzer_instance is None:
            _analyzer_instance = OptimizedRepositoryAnalyzer(config)
        return _analyzer_instance


def reset_analyzer():
    """Сбрасывает глобальный анализатор и освобождает память"""
    global _analyzer_instance
    
    with _analyzer_lock:
        if _analyzer_instance is not None:
            _analyzer_instance.cleanup()
            _analyzer_instance = None
    
    gc.collect()
