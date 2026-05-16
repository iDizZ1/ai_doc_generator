# backend/app/services/analyzers/java_analyzer.py
"""
Анализатор зависимостей Java проектов.
Поддерживает: Maven (pom.xml), Gradle (build.gradle, build.gradle.kts)
"""

import re
import logging
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass, field
import xml.etree.ElementTree as ET

logger = logging.getLogger(__name__)


@dataclass
class JavaDependency:
    """Информация о Java зависимости"""
    group_id: str
    artifact_id: str
    version: Optional[str] = None
    scope: str = "compile"  # compile, test, runtime, provided
    is_dev: bool = False
    source_file: str = ""
    
    @property
    def full_name(self) -> str:
        return f"{self.group_id}:{self.artifact_id}"
    
    @property
    def display_name(self) -> str:
        if self.version:
            return f"{self.group_id}:{self.artifact_id}:{self.version}"
        return self.full_name


@dataclass
class JavaProjectInfo:
    """Информация о Java проекте"""
    name: Optional[str] = None
    group_id: Optional[str] = None
    artifact_id: Optional[str] = None
    version: Optional[str] = None
    java_version: Optional[str] = None
    description: Optional[str] = None
    packaging: str = "jar"  # jar, war, pom, ear
    dependencies: List[JavaDependency] = field(default_factory=list)
    test_dependencies: List[JavaDependency] = field(default_factory=list)
    plugins: List[str] = field(default_factory=list)
    detected_frameworks: List[str] = field(default_factory=list)
    build_system: str = "unknown"  # maven, gradle
    modules: List[str] = field(default_factory=list)  # Для многомодульных проектов


class JavaDependencyAnalyzer:
    """
    Анализатор зависимостей Java проектов.
    
    Оптимизации:
    - Потоковый XML парсинг для больших pom.xml
    - Определение фреймворков по artifact_id
    - Пропуск parent и dependency management секций
    """
    
    # Популярные фреймворки и их артефакты
    FRAMEWORK_ARTIFACTS: Dict[str, List[str]] = {
        # Spring ecosystem
        'Spring Boot': ['spring-boot-starter', 'spring-boot-starter-web'],
        'Spring Framework': ['spring-core', 'spring-context', 'spring-beans'],
        'Spring MVC': ['spring-webmvc', 'spring-web'],
        'Spring Data': ['spring-data-jpa', 'spring-data-mongodb', 'spring-data-redis'],
        'Spring Security': ['spring-security-core', 'spring-security-web'],
        'Spring Cloud': ['spring-cloud-starter', 'spring-cloud-netflix'],
        
        # Web frameworks
        'Jakarta EE': ['jakarta.servlet-api', 'jakarta.persistence-api'],
        'Java EE': ['javax.servlet-api', 'javax.persistence'],
        'Quarkus': ['quarkus-core', 'quarkus-resteasy'],
        'Micronaut': ['micronaut-core', 'micronaut-http-server'],
        'Vert.x': ['vertx-core', 'vertx-web'],
        'Dropwizard': ['dropwizard-core'],
        'Play Framework': ['play-java', 'play-server'],
        'Spark Java': ['spark-core'],
        'Javalin': ['javalin'],
        
        # ORM/Database
        'Hibernate': ['hibernate-core', 'hibernate-entitymanager'],
        'MyBatis': ['mybatis', 'mybatis-spring'],
        'JOOQ': ['jooq'],
        'EclipseLink': ['eclipselink'],
        
        # Testing
        'JUnit 5': ['junit-jupiter', 'junit-jupiter-api'],
        'JUnit 4': ['junit'],
        'TestNG': ['testng'],
        'Mockito': ['mockito-core', 'mockito-junit-jupiter'],
        'AssertJ': ['assertj-core'],
        
        # Logging
        'SLF4J': ['slf4j-api', 'slf4j-simple'],
        'Log4j2': ['log4j-core', 'log4j-api'],
        'Logback': ['logback-classic', 'logback-core'],
        
        # JSON/Serialization
        'Jackson': ['jackson-core', 'jackson-databind'],
        'Gson': ['gson'],
        'JSON-B': ['jakarta.json.bind-api'],
        
        # HTTP Clients
        'OkHttp': ['okhttp'],
        'Apache HttpClient': ['httpclient', 'httpcore'],
        'Retrofit': ['retrofit'],
        'Feign': ['feign-core', 'spring-cloud-starter-openfeign'],
        
        # Build/Utility
        'Lombok': ['lombok'],
        'MapStruct': ['mapstruct'],
        'Guava': ['guava'],
        'Apache Commons': ['commons-lang3', 'commons-io', 'commons-collections4'],
        
        # Messaging
        'Kafka': ['kafka-clients', 'spring-kafka'],
        'RabbitMQ': ['amqp-client', 'spring-amqp'],
        
        # Security
        'JWT': ['jjwt', 'java-jwt'],
        'Bouncy Castle': ['bcprov-jdk15on'],
    }
    
    # Maven namespace
    MAVEN_NS = '{http://maven.apache.org/POM/4.0.0}'
    
    def __init__(self, max_pom_size_kb: int = 1024):
        self.max_pom_size = max_pom_size_kb * 1024
        self._framework_lookup: Dict[str, str] = {}
        self._build_framework_lookup()
    
    def _build_framework_lookup(self):
        """Создаёт обратный индекс artifact -> framework"""
        for framework, artifacts in self.FRAMEWORK_ARTIFACTS.items():
            for artifact in artifacts:
                self._framework_lookup[artifact.lower()] = framework
    
    def analyze(self, repo_path: Path) -> JavaProjectInfo:
        """
        Главный метод анализа Java проекта.
        
        Args:
            repo_path: Путь к репозиторию
            
        Returns:
            JavaProjectInfo с информацией о проекте
        """
        logger.info(f"Анализируем Java проект: {repo_path}")
        
        repo_path = Path(repo_path)
        info = JavaProjectInfo()
        
        # Определяем систему сборки и парсим
        pom_xml = repo_path / 'pom.xml'
        build_gradle = repo_path / 'build.gradle'
        build_gradle_kts = repo_path / 'build.gradle.kts'
        
        if pom_xml.exists():
            info.build_system = 'maven'
            self._parse_pom_xml(pom_xml, info)
            
            # Ищем модули
            self._find_maven_modules(repo_path, info)
            
        elif build_gradle.exists():
            info.build_system = 'gradle'
            self._parse_build_gradle(build_gradle, info)
            
        elif build_gradle_kts.exists():
            info.build_system = 'gradle-kts'
            self._parse_build_gradle_kts(build_gradle_kts, info)
        
        # Определяем фреймворки
        self._detect_frameworks(info)
        
        # Определяем версию Java
        self._detect_java_version(repo_path, info)
        
        logger.info(f"Java анализ завершён: {len(info.dependencies)} deps, "
                   f"{len(info.test_dependencies)} test deps")
        logger.info(f"   Фреймворки: {info.detected_frameworks}")
        
        return info
    
    def _parse_pom_xml(self, file_path: Path, info: JavaProjectInfo):
        """Парсит Maven pom.xml"""
        logger.debug(f"  Парсим Maven: {file_path}")
        
        try:
            # Проверяем размер файла
            if file_path.stat().st_size > self.max_pom_size:
                logger.warning(f"pom.xml слишком большой, используем упрощённый парсинг")
                self._parse_pom_simple(file_path, info)
                return
            
            # Парсим XML
            tree = ET.parse(file_path)
            root = tree.getroot()
            
            # Убираем namespace для удобства
            ns = self.MAVEN_NS
            
            # Метаданные проекта
            group_id = root.find(f'{ns}groupId')
            if group_id is not None:
                info.group_id = group_id.text
            
            artifact_id = root.find(f'{ns}artifactId')
            if artifact_id is not None:
                info.artifact_id = artifact_id.text
                info.name = artifact_id.text
            
            version = root.find(f'{ns}version')
            if version is not None:
                info.version = version.text
            
            name = root.find(f'{ns}name')
            if name is not None and name.text:
                info.name = name.text
            
            description = root.find(f'{ns}description')
            if description is not None:
                info.description = description.text
            
            packaging = root.find(f'{ns}packaging')
            if packaging is not None:
                info.packaging = packaging.text
            
            # Java version из properties
            properties = root.find(f'{ns}properties')
            if properties is not None:
                java_version = properties.find(f'{ns}java.version')
                if java_version is not None:
                    info.java_version = java_version.text
                
                maven_compiler = properties.find(f'{ns}maven.compiler.source')
                if maven_compiler is not None and not info.java_version:
                    info.java_version = maven_compiler.text
            
            # Dependencies
            dependencies = root.find(f'{ns}dependencies')
            if dependencies is not None:
                for dep_elem in dependencies.findall(f'{ns}dependency'):
                    dep = self._parse_maven_dependency(dep_elem, ns, str(file_path))
                    if dep:
                        if dep.scope == 'test':
                            info.test_dependencies.append(dep)
                        else:
                            info.dependencies.append(dep)
            
            # Plugins
            build = root.find(f'{ns}build')
            if build is not None:
                plugins = build.find(f'{ns}plugins')
                if plugins is not None:
                    for plugin in plugins.findall(f'{ns}plugin'):
                        artifact = plugin.find(f'{ns}artifactId')
                        if artifact is not None:
                            info.plugins.append(artifact.text)
                            
        except ET.ParseError as e:
            logger.warning(f"XML ошибка в {file_path}: {e}")
            self._parse_pom_simple(file_path, info)
        except Exception as e:
            logger.warning(f"Ошибка парсинга {file_path}: {e}")
    
    def _parse_pom_simple(self, file_path: Path, info: JavaProjectInfo):
        """Упрощённый regex-парсинг для больших/сломанных pom.xml"""
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            
            # groupId
            match = re.search(r'<groupId>([^<]+)</groupId>', content)
            if match and not info.group_id:
                info.group_id = match.group(1)
            
            # artifactId
            match = re.search(r'<artifactId>([^<]+)</artifactId>', content)
            if match and not info.artifact_id:
                info.artifact_id = match.group(1)
                info.name = match.group(1)
            
            # Dependencies
            dep_pattern = r'<dependency>\s*<groupId>([^<]+)</groupId>\s*<artifactId>([^<]+)</artifactId>'
            for match in re.finditer(dep_pattern, content, re.DOTALL):
                dep = JavaDependency(
                    group_id=match.group(1),
                    artifact_id=match.group(2),
                    source_file=str(file_path)
                )
                info.dependencies.append(dep)
                
        except Exception as e:
            logger.warning(f"Ошибка простого парсинга {file_path}: {e}")
    
    def _parse_maven_dependency(
        self, 
        elem: ET.Element, 
        ns: str,
        source: str
    ) -> Optional[JavaDependency]:
        """Парсит элемент dependency из pom.xml"""
        group_id = elem.find(f'{ns}groupId')
        artifact_id = elem.find(f'{ns}artifactId')
        
        if group_id is None or artifact_id is None:
            return None
        
        version_elem = elem.find(f'{ns}version')
        version = version_elem.text if version_elem is not None else None
        
        scope_elem = elem.find(f'{ns}scope')
        scope = scope_elem.text if scope_elem is not None else 'compile'
        
        return JavaDependency(
            group_id=group_id.text,
            artifact_id=artifact_id.text,
            version=version,
            scope=scope,
            is_dev=(scope == 'test'),
            source_file=source
        )
    
    def _find_maven_modules(self, repo_path: Path, info: JavaProjectInfo):
        """Находит модули в многомодульном Maven проекте"""
        pom_path = repo_path / 'pom.xml'
        
        try:
            content = pom_path.read_text(encoding='utf-8', errors='ignore')
            
            # Ищем секцию modules
            modules_match = re.search(
                r'<modules>(.*?)</modules>',
                content,
                re.DOTALL
            )
            
            if modules_match:
                for module_match in re.finditer(r'<module>([^<]+)</module>', modules_match.group(1)):
                    module_name = module_match.group(1)
                    info.modules.append(module_name)
                    
                    # Парсим pom.xml модуля
                    module_pom = repo_path / module_name / 'pom.xml'
                    if module_pom.exists():
                        self._parse_pom_xml(module_pom, info)
                        
        except Exception as e:
            logger.debug(f"Ошибка поиска модулей: {e}")
    
    def _parse_build_gradle(self, file_path: Path, info: JavaProjectInfo):
        """Парсит Gradle build.gradle (Groovy DSL)"""
        logger.debug(f"  Парсим Gradle: {file_path}")
        
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            
            # Имя проекта из settings.gradle
            settings = file_path.parent / 'settings.gradle'
            if settings.exists():
                settings_content = settings.read_text(errors='ignore')
                name_match = re.search(r"rootProject\.name\s*=\s*['\"]([^'\"]+)['\"]", settings_content)
                if name_match:
                    info.name = name_match.group(1)
            
            # Group и version
            group_match = re.search(r"group\s*=\s*['\"]([^'\"]+)['\"]", content)
            if group_match:
                info.group_id = group_match.group(1)
            
            version_match = re.search(r"version\s*=\s*['\"]([^'\"]+)['\"]", content)
            if version_match:
                info.version = version_match.group(1)
            
            # Java version
            java_match = re.search(r"sourceCompatibility\s*=\s*['\"]?([^'\"\s]+)", content)
            if java_match:
                info.java_version = java_match.group(1).replace('JavaVersion.VERSION_', '')
            
            # Dependencies
            # Паттерны: implementation 'group:artifact:version', testImplementation(...), etc
            dep_patterns = [
                r"(implementation|api|compileOnly|runtimeOnly)\s*['\"]([^:]+):([^:]+):?([^'\"]*)['\"]",
                r"(testImplementation|testCompileOnly|testRuntimeOnly)\s*['\"]([^:]+):([^:]+):?([^'\"]*)['\"]",
                r"(implementation|api|compileOnly|runtimeOnly)\s*\(['\"]([^:]+):([^:]+):?([^'\"]*)['\"]",
                r"(testImplementation|testCompileOnly|testRuntimeOnly)\s*\(['\"]([^:]+):([^:]+):?([^'\"]*)['\"]",
            ]
            
            test_scopes = {'testImplementation', 'testCompileOnly', 'testRuntimeOnly'}
            
            for pattern in dep_patterns:
                for match in re.finditer(pattern, content):
                    scope = match.group(1)
                    group_id = match.group(2)
                    artifact_id = match.group(3)
                    version = match.group(4) if match.group(4) else None
                    
                    dep = JavaDependency(
                        group_id=group_id,
                        artifact_id=artifact_id,
                        version=version,
                        scope=scope,
                        is_dev=(scope in test_scopes),
                        source_file=str(file_path)
                    )
                    
                    if scope in test_scopes:
                        info.test_dependencies.append(dep)
                    else:
                        info.dependencies.append(dep)
            
            # Plugins
            plugin_pattern = r"id\s*['\"]([^'\"]+)['\"]"
            for match in re.finditer(plugin_pattern, content):
                info.plugins.append(match.group(1))
                
        except Exception as e:
            logger.warning(f"Ошибка парсинга {file_path}: {e}")
    
    def _parse_build_gradle_kts(self, file_path: Path, info: JavaProjectInfo):
        """Парсит Gradle build.gradle.kts (Kotlin DSL)"""
        logger.debug(f"  Парсим Gradle KTS: {file_path}")
        
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            
            # Аналогично Groovy DSL, но с Kotlin синтаксисом
            
            # Group и version
            group_match = re.search(r'group\s*=\s*"([^"]+)"', content)
            if group_match:
                info.group_id = group_match.group(1)
            
            version_match = re.search(r'version\s*=\s*"([^"]+)"', content)
            if version_match:
                info.version = version_match.group(1)
            
            # Java version
            java_match = re.search(r'JavaVersion\.VERSION_(\d+)', content)
            if java_match:
                info.java_version = java_match.group(1)
            
            # Dependencies
            dep_patterns = [
                r'(implementation|api|compileOnly|runtimeOnly)\("([^:]+):([^:]+):?([^"]*)"\)',
                r'(testImplementation|testCompileOnly|testRuntimeOnly)\("([^:]+):([^:]+):?([^"]*)"\)',
            ]
            
            test_scopes = {'testImplementation', 'testCompileOnly', 'testRuntimeOnly'}
            
            for pattern in dep_patterns:
                for match in re.finditer(pattern, content):
                    scope = match.group(1)
                    group_id = match.group(2)
                    artifact_id = match.group(3)
                    version = match.group(4) if match.group(4) else None
                    
                    dep = JavaDependency(
                        group_id=group_id,
                        artifact_id=artifact_id,
                        version=version,
                        scope=scope,
                        is_dev=(scope in test_scopes),
                        source_file=str(file_path)
                    )
                    
                    if scope in test_scopes:
                        info.test_dependencies.append(dep)
                    else:
                        info.dependencies.append(dep)
            
            # Plugins
            plugin_pattern = r'id\("([^"]+)"\)'
            for match in re.finditer(plugin_pattern, content):
                info.plugins.append(match.group(1))
                
        except Exception as e:
            logger.warning(f"Ошибка парсинга {file_path}: {e}")
    
    def _detect_frameworks(self, info: JavaProjectInfo):
        """Определяет фреймворки по зависимостям"""
        all_deps = info.dependencies + info.test_dependencies
        detected = set()
        
        for dep in all_deps:
            artifact = dep.artifact_id.lower()
            
            # Прямой поиск
            if artifact in self._framework_lookup:
                detected.add(self._framework_lookup[artifact])
            
            # Поиск по частичному совпадению для spring-boot-starter-*
            if artifact.startswith('spring-boot-starter'):
                detected.add('Spring Boot')
            elif artifact.startswith('spring-cloud'):
                detected.add('Spring Cloud')
            elif artifact.startswith('quarkus'):
                detected.add('Quarkus')
            elif artifact.startswith('micronaut'):
                detected.add('Micronaut')
        
        info.detected_frameworks = list(detected)
    
    def _detect_java_version(self, repo_path: Path, info: JavaProjectInfo):
        """Определяет версию Java из различных источников"""
        if info.java_version:
            return
        
        # .java-version
        java_version_file = repo_path / '.java-version'
        if java_version_file.exists():
            try:
                info.java_version = java_version_file.read_text().strip()
                return
            except:
                pass
        
        # .sdkmanrc
        sdkmanrc = repo_path / '.sdkmanrc'
        if sdkmanrc.exists():
            try:
                content = sdkmanrc.read_text()
                match = re.search(r'java\s*=\s*(\S+)', content)
                if match:
                    info.java_version = match.group(1)
                    return
            except:
                pass
    
    def get_dependency_summary(self, info: JavaProjectInfo) -> Dict:
        """
        Создаёт сводку зависимостей для AI-анализа.
        """
        # Группируем по категориям
        categories: Dict[str, List[str]] = {
            'Frameworks': [],
            'Database/ORM': [],
            'Testing': [],
            'Logging': [],
            'Utilities': [],
            'Other': []
        }
        
        framework_groups = {'spring', 'quarkus', 'micronaut', 'vertx', 'dropwizard'}
        database_groups = {'hibernate', 'mybatis', 'jooq', 'jdbc', 'r2dbc'}
        test_artifacts = {'junit', 'mockito', 'assertj', 'testng'}
        logging_groups = {'slf4j', 'log4j', 'logback'}
        utility_groups = {'guava', 'commons', 'lombok', 'mapstruct'}
        
        for dep in info.dependencies:
            group_lower = dep.group_id.lower()
            artifact_lower = dep.artifact_id.lower()
            
            categorized = False
            
            for fw in framework_groups:
                if fw in group_lower or fw in artifact_lower:
                    categories['Frameworks'].append(dep.display_name)
                    categorized = True
                    break
            
            if not categorized:
                for db in database_groups:
                    if db in artifact_lower:
                        categories['Database/ORM'].append(dep.display_name)
                        categorized = True
                        break
            
            if not categorized:
                for test in test_artifacts:
                    if test in artifact_lower:
                        categories['Testing'].append(dep.display_name)
                        categorized = True
                        break
            
            if not categorized:
                for log in logging_groups:
                    if log in artifact_lower:
                        categories['Logging'].append(dep.display_name)
                        categorized = True
                        break
            
            if not categorized:
                for util in utility_groups:
                    if util in group_lower or util in artifact_lower:
                        categories['Utilities'].append(dep.display_name)
                        categorized = True
                        break
            
            if not categorized:
                categories['Other'].append(dep.display_name)
        
        # Убираем пустые категории
        categories = {k: v for k, v in categories.items() if v}
        
        return {
            'name': info.name,
            'group_id': info.group_id,
            'artifact_id': info.artifact_id,
            'version': info.version,
            'java_version': info.java_version,
            'build_system': info.build_system,
            'packaging': info.packaging,
            'total_dependencies': len(info.dependencies),
            'test_dependencies': len(info.test_dependencies),
            'detected_frameworks': info.detected_frameworks,
            'modules': info.modules,
            'categories': categories,
            'top_dependencies': [
                dep.display_name for dep in info.dependencies[:20]
            ]
        }
