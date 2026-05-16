# backend/app/services/analyzers/language_detector.py
"""
Детектор языков программирования.
"""

import os
import logging
from pathlib import Path
from typing import Dict, List, Optional, Generator, Set
from dataclasses import dataclass, field
from collections import defaultdict

logger = logging.getLogger(__name__)


@dataclass
class LanguageStats:
    """Статистика по языку программирования"""
    name: str
    file_count: int = 0
    total_lines: int = 0
    total_bytes: int = 0
    files: List[str] = field(default_factory=list)
    
    @property
    def percentage(self) -> float:
        return 0.0  # Вычисляется позже при подсчёте общей статистики


@dataclass
class DetectionResult:
    """Результат определения языков"""
    primary_language: str
    languages: Dict[str, LanguageStats]
    total_files: int
    total_lines: int
    total_bytes: int
    frameworks: List[str]
    build_systems: List[str]


class LanguageDetector:
    """
    Оптимизированный детектор языков программирования.

    """
    
    # Маппинг расширений файлов на языки программирования
    EXTENSION_MAP: Dict[str, str] = {
        # Основные языки
        '.py': 'Python',
        '.pyw': 'Python',
        '.pyx': 'Python',
        '.pyi': 'Python',
        
        '.java': 'Java',
        '.kt': 'Kotlin',
        '.kts': 'Kotlin',
        '.scala': 'Scala',
        '.groovy': 'Groovy',
        
        '.js': 'JavaScript',
        '.mjs': 'JavaScript',
        '.cjs': 'JavaScript',
        '.jsx': 'JavaScript',
        '.ts': 'TypeScript',
        '.tsx': 'TypeScript',
        
        '.c': 'C',
        '.h': 'C',
        '.cpp': 'C++',
        '.cc': 'C++',
        '.cxx': 'C++',
        '.hpp': 'C++',
        '.hxx': 'C++',
        
        '.cs': 'C#',
        '.fs': 'F#',
        '.fsx': 'F#',
        
        '.go': 'Go',
        '.rs': 'Rust',
        '.swift': 'Swift',
        '.m': 'Objective-C',
        '.mm': 'Objective-C++',
        
        '.rb': 'Ruby',
        '.erb': 'Ruby',
        '.rake': 'Ruby',
        
        '.php': 'PHP',
        '.phtml': 'PHP',
        
        '.pl': 'Perl',
        '.pm': 'Perl',
        
        '.lua': 'Lua',
        '.r': 'R',
        '.R': 'R',
        '.jl': 'Julia',
        '.ex': 'Elixir',
        '.exs': 'Elixir',
        '.erl': 'Erlang',
        '.hrl': 'Erlang',
        '.clj': 'Clojure',
        '.cljs': 'ClojureScript',
        '.hs': 'Haskell',
        '.lhs': 'Haskell',
        '.elm': 'Elm',
        '.dart': 'Dart',
        '.v': 'V',
        '.zig': 'Zig',
        '.nim': 'Nim',
        '.cr': 'Crystal',
        
        # Web/Markup
        '.html': 'HTML',
        '.htm': 'HTML',
        '.xhtml': 'HTML',
        '.css': 'CSS',
        '.scss': 'SCSS',
        '.sass': 'Sass',
        '.less': 'Less',
        '.vue': 'Vue',
        '.svelte': 'Svelte',
        
        # Data/Config
        '.json': 'JSON',
        '.yaml': 'YAML',
        '.yml': 'YAML',
        '.xml': 'XML',
        '.toml': 'TOML',
        '.ini': 'INI',
        '.cfg': 'Config',
        '.conf': 'Config',
        
        # Shell/Scripts
        '.sh': 'Shell',
        '.bash': 'Shell',
        '.zsh': 'Shell',
        '.fish': 'Fish',
        '.ps1': 'PowerShell',
        '.psm1': 'PowerShell',
        '.bat': 'Batch',
        '.cmd': 'Batch',
        
        # Database
        '.sql': 'SQL',
        '.pgsql': 'SQL',
        '.mysql': 'SQL',
        
        # Documentation
        '.md': 'Markdown',
        '.markdown': 'Markdown',
        '.rst': 'reStructuredText',
        '.txt': 'Text',
        '.adoc': 'AsciiDoc',
        
        # Other
        '.dockerfile': 'Dockerfile',
        '.proto': 'Protocol Buffers',
        '.graphql': 'GraphQL',
        '.gql': 'GraphQL',
    }
    
    # Имена файлов → язык (без расширения)
    FILENAME_MAP: Dict[str, str] = {
        'Dockerfile': 'Dockerfile',
        'Makefile': 'Makefile',
        'Gemfile': 'Ruby',
        'Rakefile': 'Ruby',
        'Vagrantfile': 'Ruby',
        'CMakeLists.txt': 'CMake',
        'Jenkinsfile': 'Groovy',
        'BUILD': 'Bazel',
        'WORKSPACE': 'Bazel',
    }
    
    # Файлы для определения фреймворков
    FRAMEWORK_INDICATORS: Dict[str, List[str]] = {
        'Django': ['manage.py', 'django', 'settings.py'],
        'Flask': ['flask', 'app.py'],
        'FastAPI': ['fastapi', 'main.py'],
        'React': ['react', 'package.json'],
        'Vue': ['vue', 'package.json'],
        'Angular': ['angular.json', '@angular'],
        'Spring': ['pom.xml', 'spring'],
        'Rails': ['Gemfile', 'rails'],
        'Express': ['express', 'package.json'],
        'Next.js': ['next.config.js', 'next'],
        'Nuxt': ['nuxt.config.js', 'nuxt'],
    }
    
    # Директории для игнорирования (экономия ресурсов)
    IGNORE_DIRS: Set[str] = {
        '.git', '.svn', '.hg', '.bzr',
        'node_modules', 'vendor', 'venv', 'env', '.venv',
        '__pycache__', '.pytest_cache', '.mypy_cache',
        'target', 'build', 'dist', 'out', 'bin', 'obj',
        '.idea', '.vscode', '.vs',
        'coverage', '.coverage', 'htmlcov',
        '.tox', '.nox', 'eggs', '*.egg-info',
    }
    
    # Бинарные расширения для пропуска
    BINARY_EXTENSIONS: Set[str] = {
        '.exe', '.dll', '.so', '.dylib', '.a', '.o', '.obj',
        '.pyc', '.pyo', '.class', '.jar', '.war', '.ear',
        '.zip', '.tar', '.gz', '.bz2', '.xz', '.7z', '.rar',
        '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.ico', '.webp', '.svg',
        '.mp3', '.mp4', '.avi', '.mov', '.wmv', '.flv', '.webm',
        '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx',
        '.ttf', '.otf', '.woff', '.woff2', '.eot',
        '.db', '.sqlite', '.sqlite3',
        '.lock', '.sum',
    }
    
    def __init__(
        self,
        max_file_size_kb: int = 512,  # Максимальный размер файла для анализа (KB)
        max_files: int = 5000,  # Максимальное количество файлов для анализа
        max_lines_per_file: int = 10000,  # Максимум строк для подсчёта в файле
        sample_files: bool = True  # Сохранять примеры файлов
    ):
        self.max_file_size = max_file_size_kb * 1024
        self.max_files = max_files
        self.max_lines_per_file = max_lines_per_file
        self.sample_files = sample_files
        self._stats_cache: Dict[str, LanguageStats] = {}
    
    def _should_skip_dir(self, dir_name: str) -> bool:
        """Проверяет, нужно ли пропустить директорию"""
        return dir_name in self.IGNORE_DIRS or dir_name.startswith('.')
    
    def _should_skip_file(self, file_path: Path) -> bool:
        """Проверяет, нужно ли пропустить файл"""
        # Проверяем расширение
        if file_path.suffix.lower() in self.BINARY_EXTENSIONS:
            return True
        
        # Проверяем размер
        try:
            if file_path.stat().st_size > self.max_file_size:
                return True
        except (OSError, IOError):
            return True
        
        return False
    
    def _detect_language(self, file_path: Path) -> Optional[str]:
        """Определяет язык программирования по файлу"""
        # Сначала проверяем полное имя файла
        if file_path.name in self.FILENAME_MAP:
            return self.FILENAME_MAP[file_path.name]
        
        # Затем по расширению
        suffix = file_path.suffix.lower()
        return self.EXTENSION_MAP.get(suffix)
    
    def _count_lines_streaming(self, file_path: Path) -> int:
        """
        Подсчитывает строки файла потоковым способом..
        """
        try:
            line_count = 0
            with open(file_path, 'rb') as f:
                # Читаем блоками для экономии памяти
                buf_size = 8192
                read_f = f.read
                buf = read_f(buf_size)
                while buf:
                    line_count += buf.count(b'\n')
                    if line_count > self.max_lines_per_file:
                        return self.max_lines_per_file
                    buf = read_f(buf_size)
            return line_count
        except (OSError, IOError, UnicodeDecodeError):
            return 0
    
    def _iter_source_files(self, repo_path: Path) -> Generator[Path, None, None]:
        """
        Генератор файлов исходного кода.
        """
        file_count = 0
        
        def scan_dir(path: Path) -> Generator[Path, None, None]:
            nonlocal file_count
            
            try:
                with os.scandir(path) as entries:
                    for entry in entries:
                        if file_count >= self.max_files:
                            return
                        
                        if entry.is_dir(follow_symlinks=False):
                            if not self._should_skip_dir(entry.name):
                                yield from scan_dir(Path(entry.path))
                        elif entry.is_file(follow_symlinks=False):
                            file_path = Path(entry.path)
                            if not self._should_skip_file(file_path):
                                file_count += 1
                                yield file_path
            except PermissionError:
                pass
        
        yield from scan_dir(repo_path)
    
    def detect_languages(self, repo_path: Path) -> DetectionResult:
        """
        Главный метод определения языков в репозитории.
        
        Args:
            repo_path: Путь к репозиторию
            
        Returns:
            DetectionResult с полной статистикой
        """
        logger.info(f"🔍 Анализируем языки в: {repo_path}")
        
        repo_path = Path(repo_path)
        
        # Проверяем что путь существует
        if not repo_path.exists():
            logger.warning(f"⚠️ Путь не существует: {repo_path}")
            return self._empty_result()
        
        languages: Dict[str, LanguageStats] = defaultdict(
            lambda: LanguageStats(name="")
        )
        
        total_files = 0
        total_lines = 0
        total_bytes = 0
        frameworks_found: Set[str] = set()
        build_systems_found: Set[str] = set()
        
        # Подсчитываем ВСЕ файлы для диагностики
        all_files_count = 0
        skipped_files = 0
        
        # Обходим файлы
        for file_path in self._iter_source_files(repo_path):
            all_files_count += 1
            language = self._detect_language(file_path)
            
            if not language:
                skipped_files += 1
                continue
            
            total_files += 1
            
            try:
                file_size = file_path.stat().st_size
                total_bytes += file_size
                
                # Подсчёт строк только для текстовых файлов кода
                if language not in ('JSON', 'Markdown', 'Text', 'Config'):
                    line_count = self._count_lines_streaming(file_path)
                    total_lines += line_count
                else:
                    line_count = 0
                
                # Обновляем статистику языка
                if language not in languages:
                    languages[language] = LanguageStats(name=language)
                
                stats = languages[language]
                stats.file_count += 1
                stats.total_lines += line_count
                stats.total_bytes += file_size
                
                # Сохраняем только несколько примеров файлов
                if self.sample_files and len(stats.files) < 5:
                    rel_path = str(file_path.relative_to(repo_path))
                    stats.files.append(rel_path)
                
            except (OSError, IOError) as e:
                logger.debug(f"Ошибка чтения {file_path}: {e}")
                continue
        
        # Логируем диагностику
        logger.info(f"📊 Диагностика: всего файлов просканировано: {all_files_count}, пропущено: {skipped_files}, с языком: {total_files}")
        
        # Если файлов нет, возвращаем пустой результат
        if total_files == 0:
            logger.warning(f"⚠️ Не найдено исходных файлов в {repo_path}")
            # Пробуем найти хоть какие-то файлы для диагностики
            try:
                all_files_in_repo = list(repo_path.rglob('*'))[:10]
                logger.info(f"   Примеры файлов в репо: {[str(f.name) for f in all_files_in_repo if f.is_file()]}")
            except:
                pass
            return self._empty_result()
        
        # Определяем основной язык
        if languages:
            # Сортируем по количеству строк кода (не считая конфиги/документацию)
            code_languages = {
                k: v for k, v in languages.items() 
                if k not in ('JSON', 'YAML', 'XML', 'Markdown', 'Text', 'Config', 'INI', 'TOML')
            }
            
            if code_languages:
                primary = max(code_languages.items(), key=lambda x: x[1].total_lines)
                primary_language = primary[0]
            else:
                primary = max(languages.items(), key=lambda x: x[1].file_count)
                primary_language = primary[0]
        else:
            primary_language = "Unknown"
        
        # Определяем фреймворки и билд-системы
        build_systems_found = self._detect_build_systems(repo_path)
        frameworks_found = self._detect_frameworks(repo_path, primary_language)
        
        logger.info(f"✅ Найдено {total_files} файлов, основной язык: {primary_language}")
        logger.info(f"   Языки: {list(languages.keys())}")
        
        return DetectionResult(
            primary_language=primary_language,
            languages=dict(languages),
            total_files=total_files,
            total_lines=total_lines,
            total_bytes=total_bytes,
            frameworks=list(frameworks_found),
            build_systems=list(build_systems_found)
        )
    
    def _empty_result(self) -> DetectionResult:
        """Возвращает пустой результат анализа"""
        return DetectionResult(
            primary_language="Unknown",
            languages={},
            total_files=0,
            total_lines=0,
            total_bytes=0,
            frameworks=[],
            build_systems=[]
        )
    
    def _detect_build_systems(self, repo_path: Path) -> Set[str]:
        """Определяет используемые системы сборки"""
        build_systems = set()
        
        build_indicators = {
            'Maven': ['pom.xml'],
            'Gradle': ['build.gradle', 'build.gradle.kts', 'settings.gradle'],
            'npm': ['package.json'],
            'pip': ['requirements.txt', 'setup.py', 'pyproject.toml'],
            'Poetry': ['poetry.lock', 'pyproject.toml'],
            'Pipenv': ['Pipfile', 'Pipfile.lock'],
            'Cargo': ['Cargo.toml', 'Cargo.lock'],
            'Go Modules': ['go.mod', 'go.sum'],
            'Bundler': ['Gemfile', 'Gemfile.lock'],
            'Composer': ['composer.json', 'composer.lock'],
            'CMake': ['CMakeLists.txt'],
            'Make': ['Makefile'],
            'Bazel': ['BUILD', 'WORKSPACE'],
            'Docker': ['Dockerfile', 'docker-compose.yml', 'docker-compose.yaml'],
        }
        
        for build_system, files in build_indicators.items():
            for file_name in files:
                if (repo_path / file_name).exists():
                    build_systems.add(build_system)
                    break
        
        return build_systems
    
    def _detect_frameworks(self, repo_path: Path, primary_language: str) -> Set[str]:
        """Определяет используемые фреймворки на основе файлов конфигурации"""
        frameworks = set()
        
        # Python frameworks
        if primary_language == 'Python':
            # Django
            if (repo_path / 'manage.py').exists():
                frameworks.add('Django')
            
            # FastAPI
            for f in repo_path.rglob('main.py'):
                try:
                    content = f.read_text(errors='ignore')[:2000]
                    if 'fastapi' in content.lower():
                        frameworks.add('FastAPI')
                        break
                except:
                    pass
            
            # Flask
            for f in repo_path.rglob('app.py'):
                try:
                    content = f.read_text(errors='ignore')[:2000]
                    if 'flask' in content.lower():
                        frameworks.add('Flask')
                        break
                except:
                    pass
        
        # JavaScript/TypeScript frameworks
        elif primary_language in ('JavaScript', 'TypeScript'):
            package_json = repo_path / 'package.json'
            if package_json.exists():
                try:
                    import json
                    data = json.loads(package_json.read_text(errors='ignore'))
                    deps = {
                        **data.get('dependencies', {}),
                        **data.get('devDependencies', {})
                    }
                    
                    if 'react' in deps:
                        frameworks.add('React')
                    if 'vue' in deps:
                        frameworks.add('Vue')
                    if '@angular/core' in deps:
                        frameworks.add('Angular')
                    if 'next' in deps:
                        frameworks.add('Next.js')
                    if 'nuxt' in deps:
                        frameworks.add('Nuxt')
                    if 'express' in deps:
                        frameworks.add('Express')
                    if 'svelte' in deps:
                        frameworks.add('Svelte')
                except:
                    pass
        
        # Java frameworks
        elif primary_language == 'Java':
            pom = repo_path / 'pom.xml'
            if pom.exists():
                try:
                    content = pom.read_text(errors='ignore')
                    if 'spring' in content.lower():
                        frameworks.add('Spring')
                except:
                    pass
        
        return frameworks
    
    def get_language_summary(self, result: DetectionResult) -> Dict:
        """
        Создаёт краткую сводку для использования в AI-анализе.
        """
        # Сортируем языки по количеству строк
        sorted_langs = sorted(
            result.languages.items(),
            key=lambda x: x[1].total_lines,
            reverse=True
        )
        
        # Вычисляем проценты
        total = result.total_lines or 1
        
        return {
            'primary_language': result.primary_language,
            'languages': {
                name: {
                    'files': stats.file_count,
                    'lines': stats.total_lines,
                    'percentage': round(stats.total_lines / total * 100, 1)
                }
                for name, stats in sorted_langs[:10]  # Топ-10 языков
            },
            'total_files': result.total_files,
            'total_lines': result.total_lines,
            'frameworks': result.frameworks,
            'build_systems': result.build_systems
        }
