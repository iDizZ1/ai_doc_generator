import os
import shutil
import subprocess
import json
import time
from pathlib import Path
from typing import Dict
import logging

logger = logging.getLogger(__name__)


class GitHubService:
    
    def __init__(self):
        self.temp_dir = Path.home() / ".ai_doc_gen" / "repos"
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Temp dir: {self.temp_dir}")
    
    def _safe_rmtree_windows(self, path):

        path = Path(path)
        
        if not path.exists():
            logger.warning(f"⚠️ Папка не существует: {path}")
            return
        
        logger.info(f"🧹 Удаляем: {path}")
        
        # МЕТОД 1: Стандартная очистка с изменением прав доступа
        def handle_remove_error(func, path, exc_info):
            """Обработчик ошибок удаления - меняет права и пробует снова"""
            import stat
            if not os.access(path, os.W_OK):
                os.chmod(path, stat.S_IWUSR | stat.S_IREAD)
                func(path)
            else:
                raise exc_info[1]
        
        try:
            shutil.rmtree(path, onerror=handle_remove_error)
            logger.info(f"Удалена через shutil.rmtree")
            return
        except Exception as e:
            logger.warning(f"shutil.rmtree не сработал: {e}")
        
        # МЕТОД 2: Закрываем git процессы и пробуем снова
        try:
            logger.info("Пытаемся закрыть git процессы...")
            subprocess.run(
                ['taskkill', '/F', '/IM', 'git.exe'],
                capture_output=True,
                timeout=5
            )
            time.sleep(1)  # Даём время на релиз файлов
            
            shutil.rmtree(path, onerror=handle_remove_error)
            logger.info(f"Удалена после taskkill")
            return
        except Exception as e:
            logger.warning(f"⚠️ После taskkill не сработал: {e}")
        
        # МЕТОД 3: Удаляем через cmd.exe
        try:
            logger.info("🔄 Пытаемся удалить через cmd.exe...")
            # Экранируем кавычками для безопасности
            cmd = f'rmdir /s /q "{path}"'
            result = subprocess.run(
                ['cmd', '/c', cmd],
                capture_output=True,
                timeout=10,
                text=True
            )
            
            if result.returncode == 0:
                logger.info(f" Удалена через cmd.exe")
                time.sleep(0.5)
                return
            else:
                logger.warning(f"cmd.exe вернул ошибку: {result.stderr}")
        except Exception as e:
            logger.warning(f"cmd.exe не сработал: {e}")
        
        # МЕТОД 4: Последняя попытка - PowerShell
        try:
            logger.info("Пытаемся удалить через PowerShell...")
            cmd = f'Remove-Item -Path "{path}" -Recurse -Force'
            subprocess.run(
                ['powershell', '-Command', cmd],
                capture_output=True,
                timeout=10
            )
            
            if not path.exists():
                logger.info(f"Удалена через PowerShell")
                time.sleep(0.5)
                return
        except Exception as e:
            logger.warning(f"PowerShell не сработал: {e}")
        
        # МЕТОД 5: Если всё ещё существует - удаляем файлы по одному
        if path.exists():
            logger.warning(f"Папка всё ещё существует, удаляем файлы по одному...")
            try:
                for item in path.rglob('*'):
                    try:
                        if item.is_file():
                            os.chmod(item, 0o777)
                            item.unlink()
                        elif item.is_dir():
                            os.chmod(item, 0o777)
                    except Exception as e:
                        logger.warning(f"Не удалось удалить {item}: {e}")
                
                # Пробуем удалить пустую папку
                shutil.rmtree(path, ignore_errors=True)
                logger.info(f"Удалена по одному файлу")
            except Exception as e:
                logger.error(f"Не удалось удалить: {e}")
                # Не пробрасываем ошибку - лучше клонировать в новую папку
    
    def _generate_unique_clone_dir(self, repo_name: str) -> Path:
        """Генерирует уникальное имя для папки, если оно уже занято"""
        clone_dir = self.temp_dir / repo_name
        
        if not clone_dir.exists():
            return clone_dir
        
        # Если папка существует, добавляем числовой суффикс
        counter = 1
        while True:
            new_name = f"{repo_name}_{counter}"
            clone_dir = self.temp_dir / new_name
            if not clone_dir.exists():
                logger.info(f"Папка {repo_name} занята, используем {new_name}")
                return clone_dir
            counter += 1
            if counter > 100:  # Предостережение от бесконечного цикла
                break
        
        return self.temp_dir / repo_name
    
    def clone_repository(self, repo_url: str) -> Path:

        try:
            # Генерируем название папки
            repo_name = repo_url.split('/')[-1].replace('.git', '')
            clone_dir = self._generate_unique_clone_dir(repo_name)
            
            logger.info(f"Клонирование: {repo_url}")
            logger.info(f"В папку: {clone_dir}")
            
            # Удаляем папку ДО клонирования
            if clone_dir.exists():
                logger.warning(f"Папка уже существует, удаляем...")
                self._safe_rmtree_windows(clone_dir)
                
                # Если всё ещё существует - используем другой путь
                if clone_dir.exists():
                    logger.warning(f"Не смогли удалить, используем другой путь...")
                    clone_dir = self._generate_unique_clone_dir(repo_name)
            
            # Убеждаемся, что папка не существует
            if clone_dir.exists():
                logger.error(f"КРИТИЧЕСКАЯ ОШИБКА: Папка {clone_dir} не удалась удалить!")
                raise Exception(f"Cannot remove directory: {clone_dir}")
            
            logger.info(f"Путь очищен, готовы к клонированию")
            
            logger.info(f"Запускаем git clone...")
            result = subprocess.run(
                ['git', 'clone', '--depth', '1', repo_url, str(clone_dir)],
                capture_output=True,
                timeout=120,
                text=True
            )
            
            if result.returncode != 0:
                logger.error(f"Git clone error:")
                logger.error(f"   STDOUT: {result.stdout}")
                logger.error(f"   STDERR: {result.stderr}")
                raise Exception(f"Failed to clone: {result.stderr}")
            
            logger.info(f"Репозиторий успешно клонирован")
            return clone_dir
            
        except Exception as e:
            logger.error(f"Clone error: {str(e)}", exc_info=True)
            raise
    
    def get_project_structure(self, repo_path: Path) -> Dict:
        try:
            repo_path = Path(repo_path)
            file_count = 0
            languages = {}
            
            logger.info(f"Анализируем структуру: {repo_path}")
            
            # Подсчитываем файлы и определяем языки
            for file_path in repo_path.rglob('*'):
                if file_path.is_file() and not str(file_path).startswith(str(repo_path / '.git')):
                    file_count += 1
                    
                    # Определяем язык по расширению
                    suffix = file_path.suffix
                    if suffix:
                        lang_map = {
                            '.py': 'Python',
                            '.js': 'JavaScript',
                            '.ts': 'TypeScript',
                            '.java': 'Java',
                            '.cpp': 'C++',
                            '.c': 'C',
                            '.go': 'Go',
                            '.rb': 'Ruby',
                            '.php': 'PHP',
                            '.rs': 'Rust',
                            '.html': 'HTML',
                            '.css': 'CSS',
                            '.json': 'JSON',
                            '.sql': 'SQL',
                            '.md': 'Markdown'
                        }
                        lang = lang_map.get(suffix, suffix[1:].upper())
                        languages[lang] = languages.get(lang, 0) + 1
            
            structure = {
                'file_count': file_count,
                'languages': languages,
                'root': str(repo_path)
            }
            
            logger.info(f"{file_count} файлов, языки: {languages}")
            return structure
            
        except Exception as e:
            logger.error(f"Structure error: {str(e)}", exc_info=True)
            raise
    
    def get_repository_metadata(self, repo_url: str) -> Dict:
        """Get repository metadata from GitHub API"""
        try:
            # Преобразуем URL в API URL
            parts = repo_url.replace('https://', '').replace('http://', '').replace('.git', '')
            parts = parts.replace('github.com/', '')
            
            api_url = f"https://api.github.com/repos/{parts}"
            logger.info(f"📡 GitHub API: {api_url}")
            
            import requests
            response = requests.get(api_url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                metadata = {
                    'name': data.get('name', 'Unknown'),
                    'description': data.get('description', ''),
                    'language': data.get('language', 'Unknown'),
                    'stars': data.get('stargazers_count', 0),
                    'forks': data.get('forks_count', 0),
                    'url': data.get('html_url', repo_url)
                }
                logger.info(f"Metadata: {metadata['name']} ({metadata['language']}) {metadata['stars']}")
                return metadata
            else:
                logger.warning(f"GitHub API error: {response.status_code}")
                return {
                    'name': 'Unknown',
                    'description': '',
                    'language': 'Unknown',
                    'stars': 0,
                    'forks': 0,
                    'url': repo_url
                }
                
        except Exception as e:
            logger.warning(f"Metadata fetch error: {str(e)}")
            return {
                'name': 'Unknown',
                'description': '',
                'language': 'Unknown',
                'stars': 0,
                'forks': 0,
                'url': repo_url
            }
    
    def extract_key_files(self, repo_path: Path) -> Dict[str, str]:
        """Extract key files (README, main source files, config)"""
        try:
            repo_path = Path(repo_path)
            key_files = {}
            
            logger.info(f"Извлекаем ключевые файлы...")
            
            # Ищем важные файлы
            important_files = [
                'README.md', 'README.txt', 'README',
                'setup.py', 'package.json', 'pom.xml', 'build.gradle',
                'requirements.txt', 'Pipfile', 'Gemfile',
                '.env.example', 'docker-compose.yml', 'Dockerfile',
                'main.py', 'app.js', 'index.js', 'Main.java'
            ]
            
            for file_name in important_files:
                for file_path in repo_path.rglob(file_name):
                    if file_path.is_file():
                        try:
                            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                                content = f.read()[:1000]
                                key_files[file_name] = content
                                logger.info(f"{file_name}")
                                break
                        except Exception as e:
                            logger.warning(f"Cannot read {file_name}: {e}")
            
            logger.info(f"Извлечено {len(key_files)} файлов")
            return key_files
            
        except Exception as e:
            logger.error(f"Extract error: {str(e)}", exc_info=True)
            return {}
    
    def cleanup_repository(self, repo_path: Path):
        """Очистка репозитория после анализа"""
        try:
            repo_path = Path(repo_path)
            if not repo_path.exists():
                logger.warning(f"Папка уже удалена: {repo_path}")
                return
            
            logger.info(f"Очистка: {repo_path}")
            self._safe_rmtree_windows(repo_path)
            logger.info(f"Папка очищена")
            
        except Exception as e:
            logger.error(f"Cleanup error: {str(e)}")
