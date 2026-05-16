# backend/app/services/analyzers/python_analyzer.py
"""
Анализатор зависимостей Python проектов.
Поддерживает: requirements.txt, setup.py, pyproject.toml, Pipfile, setup.cfg
"""

import re
import logging
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class PythonDependency:
    """Информация о Python зависимости"""
    name: str
    version_spec: Optional[str] = None
    extras: List[str] = field(default_factory=list)
    is_dev: bool = False
    source_file: str = ""
    
    @property
    def display_name(self) -> str:
        if self.version_spec:
            return f"{self.name}{self.version_spec}"
        return self.name


@dataclass
class PythonProjectInfo:
    """Информация о Python проекте"""
    name: Optional[str] = None
    version: Optional[str] = None
    python_version: Optional[str] = None
    description: Optional[str] = None
    dependencies: List[PythonDependency] = field(default_factory=list)
    dev_dependencies: List[PythonDependency] = field(default_factory=list)
    entry_points: Dict[str, str] = field(default_factory=dict)
    detected_frameworks: List[str] = field(default_factory=list)
    package_manager: str = "pip"


class PythonDependencyAnalyzer:
    """
    Анализатор зависимостей Python проектов.
    
    - Парсинг без загрузки всего файла в память для больших requirements.txt
    - Кэширование популярных пакетов для быстрого определения типа
    - Определение фреймворков по зависимостям
    """
    
    # Популярные фреймворки и их пакеты
    FRAMEWORK_PACKAGES: Dict[str, List[str]] = {
        'Django': ['django', 'djangorestframework', 'django-rest-framework'],
        'Flask': ['flask', 'flask-restful', 'flask-sqlalchemy'],
        'FastAPI': ['fastapi', 'starlette'],
        'Tornado': ['tornado'],
        'Pyramid': ['pyramid'],
        'aiohttp': ['aiohttp'],
        'Sanic': ['sanic'],
        'Bottle': ['bottle'],
        'Falcon': ['falcon'],
        'CherryPy': ['cherrypy'],
        
        # Data Science
        'NumPy': ['numpy'],
        'Pandas': ['pandas'],
        'Scikit-learn': ['scikit-learn', 'sklearn'],
        'TensorFlow': ['tensorflow', 'tensorflow-gpu'],
        'PyTorch': ['torch', 'pytorch'],
        'Keras': ['keras'],
        'Matplotlib': ['matplotlib'],
        'Seaborn': ['seaborn'],
        'Plotly': ['plotly'],
        
        # ORM/Database
        'SQLAlchemy': ['sqlalchemy'],
        'Django ORM': ['django'],
        'Peewee': ['peewee'],
        'Tortoise ORM': ['tortoise-orm'],
        'Pony ORM': ['pony'],
        'MongoEngine': ['mongoengine'],
        
        # Async
        'asyncio': ['asyncio', 'aiofiles', 'aiomysql', 'aiopg'],
        'Celery': ['celery'],
        
        # Testing
        'pytest': ['pytest'],
        'unittest': [],
        'nose': ['nose', 'nose2'],
        
        # CLI
        'Click': ['click'],
        'Typer': ['typer'],
        'argparse': [],
        
        # Scraping
        'Scrapy': ['scrapy'],
        'BeautifulSoup': ['beautifulsoup4', 'bs4'],
        'Selenium': ['selenium'],
        'Playwright': ['playwright'],
        
        # API Clients
        'Requests': ['requests'],
        'httpx': ['httpx'],
        'aiohttp Client': ['aiohttp'],
    }
    
    # Паттерны версий в requirements.txt
    VERSION_PATTERNS = [
        r'==',  # Exact
        r'>=',  # Greater or equal
        r'<=',  # Less or equal
        r'~=',  # Compatible
        r'!=',  # Not equal
        r'>',   # Greater
        r'<',   # Less
    ]
    
    def __init__(self, max_requirements_lines: int = 1000):
        self.max_requirements_lines = max_requirements_lines
        self._framework_lookup: Dict[str, str] = {}
        self._build_framework_lookup()
    
    def _build_framework_lookup(self):
        """Создаёт обратный индекс пакет -> фреймворк"""
        for framework, packages in self.FRAMEWORK_PACKAGES.items():
            for pkg in packages:
                self._framework_lookup[pkg.lower()] = framework
    
    def analyze(self, repo_path: Path) -> PythonProjectInfo:
        """
        Главный метод анализа Python проекта.
        
        Args:
            repo_path: Путь к репозиторию
            
        Returns:
            PythonProjectInfo с информацией о проекте
        """
        logger.info(f"🐍 Анализируем Python проект: {repo_path}")
        
        repo_path = Path(repo_path)
        info = PythonProjectInfo()
        
        # Приоритет источников: pyproject.toml > setup.py > setup.cfg > requirements.txt
        
        # 1. pyproject.toml (современный стандарт)
        pyproject = repo_path / 'pyproject.toml'
        if pyproject.exists():
            self._parse_pyproject_toml(pyproject, info)
            info.package_manager = 'poetry' if (repo_path / 'poetry.lock').exists() else 'pip'
        
        # 2. setup.py (классический)
        setup_py = repo_path / 'setup.py'
        if setup_py.exists():
            self._parse_setup_py(setup_py, info)
        
        # 3. setup.cfg
        setup_cfg = repo_path / 'setup.cfg'
        if setup_cfg.exists():
            self._parse_setup_cfg(setup_cfg, info)
        
        # 4. requirements.txt
        for req_file in ['requirements.txt', 'requirements-dev.txt', 'requirements_dev.txt',
                          'requirements/base.txt', 'requirements/dev.txt',
                          'requirements/prod.txt', 'requirements/production.txt']:
            req_path = repo_path / req_file
            if req_path.exists():
                is_dev = 'dev' in req_file.lower()
                self._parse_requirements_txt(req_path, info, is_dev)
        
        # 5. Pipfile
        pipfile = repo_path / 'Pipfile'
        if pipfile.exists():
            self._parse_pipfile(pipfile, info)
            info.package_manager = 'pipenv'
        
        # Определяем фреймворки по зависимостям
        self._detect_frameworks(info)
        
        # Определяем версию Python
        self._detect_python_version(repo_path, info)
        
        logger.info(f"✅ Python анализ завершён: {len(info.dependencies)} deps, "
                   f"{len(info.dev_dependencies)} dev deps")
        logger.info(f"   Фреймворки: {info.detected_frameworks}")
        
        return info
    
    def _parse_requirements_txt(
        self, 
        file_path: Path, 
        info: PythonProjectInfo,
        is_dev: bool = False
    ):
        """
        Парсит requirements.txt построчно (экономит память).
        """
        logger.debug(f"  Парсим: {file_path}")
        
        try:
            line_count = 0
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                for line in f:
                    if line_count >= self.max_requirements_lines:
                        logger.warning(f"Превышен лимит строк в {file_path}")
                        break
                    line_count += 1
                    
                    dep = self._parse_requirement_line(line, str(file_path), is_dev)
                    if dep:
                        if is_dev:
                            info.dev_dependencies.append(dep)
                        else:
                            info.dependencies.append(dep)
                            
        except Exception as e:
            logger.warning(f"Ошибка парсинга {file_path}: {e}")
    
    def _parse_requirement_line(
        self, 
        line: str, 
        source: str,
        is_dev: bool = False
    ) -> Optional[PythonDependency]:
        """Парсит одну строку requirements.txt"""
        line = line.strip()
        
        # Пропускаем пустые строки, комментарии, опции
        if not line or line.startswith('#') or line.startswith('-'):
            return None
        
        # Пропускаем ссылки на git/url
        if line.startswith('git+') or line.startswith('http'):
            return None
        
        # Убираем комментарии в конце строки
        if '#' in line:
            line = line.split('#')[0].strip()
        
        # Убираем маркеры окружения (например, ; python_version >= "3.6")
        if ';' in line:
            line = line.split(';')[0].strip()
        
        # Парсим extras [extra1,extra2]
        extras = []
        if '[' in line and ']' in line:
            match = re.match(r'([a-zA-Z0-9_-]+)\[([^\]]+)\](.*)', line)
            if match:
                name = match.group(1)
                extras = [e.strip() for e in match.group(2).split(',')]
                version_part = match.group(3)
            else:
                return None
        else:
            # Парсим имя и версию
            version_match = re.match(r'([a-zA-Z0-9_-]+)(.*)', line)
            if not version_match:
                return None
            name = version_match.group(1)
            version_part = version_match.group(2)
        
        # Очищаем версию
        version_spec = version_part.strip() if version_part.strip() else None
        
        return PythonDependency(
            name=name,
            version_spec=version_spec,
            extras=extras,
            is_dev=is_dev,
            source_file=source
        )
    
    def _parse_pyproject_toml(self, file_path: Path, info: PythonProjectInfo):
        """Парсит pyproject.toml"""
        logger.debug(f"  Парсим: {file_path}")
        
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            
            # Простой парсинг без toml библиотеки (для минимизации зависимостей)
            
            # Имя проекта
            name_match = re.search(r'name\s*=\s*["\']([^"\']+)["\']', content)
            if name_match:
                info.name = name_match.group(1)
            
            # Версия
            version_match = re.search(r'version\s*=\s*["\']([^"\']+)["\']', content)
            if version_match:
                info.version = version_match.group(1)
            
            # Описание
            desc_match = re.search(r'description\s*=\s*["\']([^"\']+)["\']', content)
            if desc_match:
                info.description = desc_match.group(1)
            
            # Python version
            python_match = re.search(r'python\s*=\s*["\']([^"\']+)["\']', content)
            if python_match:
                info.python_version = python_match.group(1)
            
            # Dependencies (Poetry style)
            deps_section = re.search(
                r'\[tool\.poetry\.dependencies\](.*?)(?:\[|\Z)', 
                content, 
                re.DOTALL
            )
            if deps_section:
                for line in deps_section.group(1).split('\n'):
                    dep = self._parse_toml_dependency(line, str(file_path))
                    if dep and dep.name.lower() != 'python':
                        info.dependencies.append(dep)
            
            # Dev dependencies
            dev_deps_section = re.search(
                r'\[tool\.poetry\.dev-dependencies\](.*?)(?:\[|\Z)',
                content,
                re.DOTALL
            )
            if dev_deps_section:
                for line in dev_deps_section.group(1).split('\n'):
                    dep = self._parse_toml_dependency(line, str(file_path), is_dev=True)
                    if dep:
                        info.dev_dependencies.append(dep)
            
            # PEP 621 style dependencies
            pep621_deps = re.search(
                r'dependencies\s*=\s*\[(.*?)\]',
                content,
                re.DOTALL
            )
            if pep621_deps:
                deps_str = pep621_deps.group(1)
                for match in re.finditer(r'["\']([^"\']+)["\']', deps_str):
                    dep = self._parse_requirement_line(match.group(1), str(file_path))
                    if dep:
                        info.dependencies.append(dep)
                        
        except Exception as e:
            logger.warning(f"Ошибка парсинга {file_path}: {e}")
    
    def _parse_toml_dependency(
        self, 
        line: str, 
        source: str,
        is_dev: bool = False
    ) -> Optional[PythonDependency]:
        """Парсит зависимость из TOML формата"""
        line = line.strip()
        if not line or line.startswith('#') or line.startswith('['):
            return None
        
        # Формат: name = "version" или name = {version = "...", ...}
        match = re.match(r'([a-zA-Z0-9_-]+)\s*=\s*(.+)', line)
        if not match:
            return None
        
        name = match.group(1)
        value = match.group(2).strip()
        
        # Простая версия
        if value.startswith('"') or value.startswith("'"):
            version = value.strip('"\'')
            return PythonDependency(
                name=name,
                version_spec=f"=={version}" if not any(
                    op in version for op in ['>', '<', '=', '^', '~']
                ) else version,
                is_dev=is_dev,
                source_file=source
            )
        
        # Словарь версии
        if value.startswith('{'):
            version_match = re.search(r'version\s*=\s*["\']([^"\']+)["\']', value)
            extras_match = re.search(r'extras\s*=\s*\[([^\]]+)\]', value)
            
            extras = []
            if extras_match:
                extras = [e.strip().strip('"\'') for e in extras_match.group(1).split(',')]
            
            return PythonDependency(
                name=name,
                version_spec=version_match.group(1) if version_match else None,
                extras=extras,
                is_dev=is_dev,
                source_file=source
            )
        
        return None
    
    def _parse_setup_py(self, file_path: Path, info: PythonProjectInfo):
        """Парсит setup.py (базовый парсинг без выполнения)"""
        logger.debug(f"  Парсим: {file_path}")
        
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            
            # Имя проекта
            name_match = re.search(r'name\s*=\s*["\']([^"\']+)["\']', content)
            if name_match and not info.name:
                info.name = name_match.group(1)
            
            # Версия
            version_match = re.search(r'version\s*=\s*["\']([^"\']+)["\']', content)
            if version_match and not info.version:
                info.version = version_match.group(1)
            
            # install_requires
            install_req = re.search(
                r'install_requires\s*=\s*\[(.*?)\]',
                content,
                re.DOTALL
            )
            if install_req:
                for match in re.finditer(r'["\']([^"\']+)["\']', install_req.group(1)):
                    dep = self._parse_requirement_line(match.group(1), str(file_path))
                    if dep:
                        info.dependencies.append(dep)
            
            # extras_require
            extras_req = re.search(
                r'extras_require\s*=\s*\{(.*?)\}',
                content,
                re.DOTALL
            )
            if extras_req:
                # Ищем dev зависимости
                dev_match = re.search(
                    r'["\'](?:dev|test|testing)["\']:\s*\[(.*?)\]',
                    extras_req.group(1),
                    re.DOTALL
                )
                if dev_match:
                    for match in re.finditer(r'["\']([^"\']+)["\']', dev_match.group(1)):
                        dep = self._parse_requirement_line(
                            match.group(1), str(file_path), is_dev=True
                        )
                        if dep:
                            info.dev_dependencies.append(dep)
                            
        except Exception as e:
            logger.warning(f"Ошибка парсинга {file_path}: {e}")
    
    def _parse_setup_cfg(self, file_path: Path, info: PythonProjectInfo):
        """Парсит setup.cfg"""
        logger.debug(f"  Парсим: {file_path}")
        
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            
            # Ищем секцию [options]
            options_match = re.search(
                r'\[options\](.*?)(?:\[|\Z)',
                content,
                re.DOTALL
            )
            if options_match:
                options = options_match.group(1)
                
                # install_requires
                install_match = re.search(
                    r'install_requires\s*=\s*(.*?)(?:\n\S|\Z)',
                    options,
                    re.DOTALL
                )
                if install_match:
                    for line in install_match.group(1).split('\n'):
                        line = line.strip()
                        if line and not line.startswith('#'):
                            dep = self._parse_requirement_line(line, str(file_path))
                            if dep:
                                info.dependencies.append(dep)
                                
        except Exception as e:
            logger.warning(f"Ошибка парсинга {file_path}: {e}")
    
    def _parse_pipfile(self, file_path: Path, info: PythonProjectInfo):
        """Парсит Pipfile"""
        logger.debug(f"  Парсим: {file_path}")
        
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            
            # [packages]
            packages_match = re.search(
                r'\[packages\](.*?)(?:\[|\Z)',
                content,
                re.DOTALL
            )
            if packages_match:
                for line in packages_match.group(1).split('\n'):
                    dep = self._parse_pipfile_line(line, str(file_path))
                    if dep:
                        info.dependencies.append(dep)
            
            # [dev-packages]
            dev_packages_match = re.search(
                r'\[dev-packages\](.*?)(?:\[|\Z)',
                content,
                re.DOTALL
            )
            if dev_packages_match:
                for line in dev_packages_match.group(1).split('\n'):
                    dep = self._parse_pipfile_line(line, str(file_path), is_dev=True)
                    if dep:
                        info.dev_dependencies.append(dep)
            
            # Python version
            python_match = re.search(
                r'python_version\s*=\s*["\']([^"\']+)["\']',
                content
            )
            if python_match:
                info.python_version = python_match.group(1)
                
        except Exception as e:
            logger.warning(f"Ошибка парсинга {file_path}: {e}")
    
    def _parse_pipfile_line(
        self, 
        line: str, 
        source: str,
        is_dev: bool = False
    ) -> Optional[PythonDependency]:
        """Парсит строку Pipfile"""
        line = line.strip()
        if not line or line.startswith('#'):
            return None
        
        # Формат: name = "version" или name = "*"
        match = re.match(r'([a-zA-Z0-9_-]+)\s*=\s*(.+)', line)
        if not match:
            return None
        
        name = match.group(1)
        value = match.group(2).strip().strip('"\'')
        
        version = None if value == '*' else value
        
        return PythonDependency(
            name=name,
            version_spec=version,
            is_dev=is_dev,
            source_file=source
        )
    
    def _detect_frameworks(self, info: PythonProjectInfo):
        """Определяет фреймворки по зависимостям"""
        all_deps = info.dependencies + info.dev_dependencies
        detected = set()
        
        for dep in all_deps:
            dep_name = dep.name.lower().replace('_', '-')
            if dep_name in self._framework_lookup:
                detected.add(self._framework_lookup[dep_name])
        
        info.detected_frameworks = list(detected)
    
    def _detect_python_version(self, repo_path: Path, info: PythonProjectInfo):
        """Определяет версию Python из различных источников"""
        if info.python_version:
            return
        
        # .python-version
        python_version_file = repo_path / '.python-version'
        if python_version_file.exists():
            try:
                info.python_version = python_version_file.read_text().strip()
                return
            except:
                pass
        
        # runtime.txt (Heroku)
        runtime_file = repo_path / 'runtime.txt'
        if runtime_file.exists():
            try:
                content = runtime_file.read_text().strip()
                if content.startswith('python-'):
                    info.python_version = content.replace('python-', '')
                    return
            except:
                pass
    
    def get_dependency_summary(self, info: PythonProjectInfo) -> Dict:
        """
        Создаёт сводку зависимостей для AI-анализа.
        """
        # Группируем по категориям
        categories: Dict[str, List[str]] = {
            'Web Frameworks': [],
            'Data Science': [],
            'Database': [],
            'Testing': [],
            'CLI': [],
            'HTTP': [],
            'Other': []
        }
        
        web_frameworks = {'django', 'flask', 'fastapi', 'tornado', 'pyramid', 
                         'aiohttp', 'sanic', 'bottle', 'falcon', 'cherrypy'}
        data_science = {'numpy', 'pandas', 'scikit-learn', 'tensorflow', 
                       'pytorch', 'torch', 'keras', 'matplotlib', 'seaborn'}
        database = {'sqlalchemy', 'psycopg2', 'pymysql', 'pymongo', 
                   'redis', 'peewee', 'tortoise-orm'}
        testing = {'pytest', 'nose', 'unittest', 'mock', 'coverage', 'tox'}
        cli = {'click', 'typer', 'argparse', 'fire'}
        http = {'requests', 'httpx', 'aiohttp', 'urllib3'}
        
        for dep in info.dependencies:
            name_lower = dep.name.lower()
            
            if name_lower in web_frameworks:
                categories['Web Frameworks'].append(dep.display_name)
            elif name_lower in data_science:
                categories['Data Science'].append(dep.display_name)
            elif name_lower in database:
                categories['Database'].append(dep.display_name)
            elif name_lower in testing:
                categories['Testing'].append(dep.display_name)
            elif name_lower in cli:
                categories['CLI'].append(dep.display_name)
            elif name_lower in http:
                categories['HTTP'].append(dep.display_name)
            else:
                categories['Other'].append(dep.display_name)
        
        # Убираем пустые категории
        categories = {k: v for k, v in categories.items() if v}
        
        return {
            'name': info.name,
            'version': info.version,
            'python_version': info.python_version,
            'package_manager': info.package_manager,
            'total_dependencies': len(info.dependencies),
            'dev_dependencies': len(info.dev_dependencies),
            'detected_frameworks': info.detected_frameworks,
            'categories': categories,
            'top_dependencies': [
                dep.display_name for dep in info.dependencies[:20]
            ]
        }
