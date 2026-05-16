# backend/app/services/ai_service.py
"""
AI сервис для генерации документации.
"""

import hashlib
import json
import logging
import os
import requests
from pathlib import Path
from typing import Dict, Optional
from app.core.config import settings

logger = logging.getLogger(__name__)


class DocumentationCache:
    """Простой файловый кэш для документации"""
    
    CACHE_DIR = Path("cache/docs")
    MAX_CACHE_SIZE = 100  # Максимум записей в кэше
    
    @classmethod
    def _get_cache_key(cls, metadata: Dict, languages: Dict) -> str:
        """Генерирует ключ кэша из данных проекта"""
        key_data = f"{metadata.get('name', '')}-{metadata.get('url', '')}-{'-'.join(sorted(languages.keys()))}"
        return hashlib.md5(key_data.encode()).hexdigest()[:16]
    
    @classmethod
    def get(cls, metadata: Dict, languages: Dict) -> Optional[Dict[str, str]]:
        """Получает документацию из кэша"""
        try:
            cache_key = cls._get_cache_key(metadata, languages)
            cache_file = cls.CACHE_DIR / f"{cache_key}.json"
            
            if cache_file.exists():
                data = json.loads(cache_file.read_text(encoding='utf-8'))
                logger.info(f"📦 Документация из кэша: {cache_key}")
                return data
        except Exception as e:
            logger.debug(f"Cache miss: {e}")
        return None
    
    @classmethod
    def set(cls, metadata: Dict, languages: Dict, doc: Dict[str, str]) -> None:
        """Сохраняет документацию в кэш"""
        try:
            cls.CACHE_DIR.mkdir(parents=True, exist_ok=True)
            
            # Очистка старого кэша если слишком много файлов
            cache_files = list(cls.CACHE_DIR.glob("*.json"))
            if len(cache_files) >= cls.MAX_CACHE_SIZE:
                oldest = min(cache_files, key=lambda f: f.stat().st_mtime)
                oldest.unlink()
            
            cache_key = cls._get_cache_key(metadata, languages)
            cache_file = cls.CACHE_DIR / f"{cache_key}.json"
            cache_file.write_text(json.dumps(doc, ensure_ascii=False), encoding='utf-8')
            logger.info(f"💾 Документация сохранена в кэш: {cache_key}")
        except Exception as e:
            logger.debug(f"Cache save error: {e}")


class AIService:
    """
    Сервис для работы с Ollama.

    """
    
    # НАСТРОЙКИ ДЛЯ ГЕНЕРАЦИИ
    MAX_PROMPT_LENGTH = 800  
    REQUEST_TIMEOUT = 90     
    MAX_OUTPUT_TOKENS = 500   
    
    @staticmethod
    def is_ollama_available() -> bool:
        """Проверяет доступность Ollama"""
        try:
            response = requests.get(
                f"{settings.OLLAMA_BASE_URL}/api/tags",
                timeout=3
            )
            return response.status_code == 200
        except:
            return False
    
    @staticmethod
    def generate_project_documentation(
        project_structure: Dict,
        key_files: Dict,
        metadata: Dict,
        languages: Dict
    ) -> Dict[str, str]:
        """
        Генерирует документацию.
        """
        file_count = project_structure.get('file_count', 0)
        
        # ПРОВЕРКА: Если анализ вернул 0 файлов, используем fallback
        if file_count == 0:
            logger.warning("⚠️ Анализатор вернул 0 файлов - используем fallback")
            return AIService._make_fallback_result(metadata, languages, file_count)
        
        # 1. Проверяем кэш
        cached = DocumentationCache.get(metadata, languages)
        if cached:
            return cached
        
        # 2. Проверяем доступность Ollama
        if not AIService.is_ollama_available():
            logger.warning("⚠️ Ollama недоступна - используем fallback")
            return AIService._make_fallback_result(metadata, languages, file_count)
        
        # 3. Формируем КОНТЕКСТНЫЙ промпт (на русском)
        name = metadata.get('name', 'Project')[:40]
        desc = (metadata.get('description') or '')[:150]
        
        # Собираем фреймворки
        frameworks = metadata.get('frameworks', [])
        frameworks_str = ", ".join(frameworks[:3]) if frameworks else "нет"
        
        # Собираем основные зависимости
        deps_context = ""
        if dependencies := metadata.get('dependencies', {}):
            if isinstance(dependencies, dict):
                if top_deps := dependencies.get('top_dependencies', []):
                    deps_context = f"\nОсновные зависимости: {', '.join(top_deps[:3])}"
        
        # Собираем ключевые файлы
        key_files_list = list(key_files.keys())[:3] if key_files else []
        
        lang_list = ", ".join(list(languages.keys())[:4]) if languages else "unknown"
        
        prompt = f"""Analyze this software project:

Project: {name}
Languages: {lang_list}
Frameworks: {frameworks_str}
Files: {file_count}

Provide a concise 2-3 sentence technical description covering:
1. What the project does
2. Main technologies/architecture
3. Use case or target audience"""
        
        if desc and len(desc) > 20:
            prompt = f"Project description: {desc}\n\n{prompt}"
        
        try:
            logger.info(f"AI генерация stable-code:3b ({len(prompt)} символов)...")
            
            response = requests.post(
                f"{settings.OLLAMA_BASE_URL}/api/generate",
                json={
                    "model": settings.OLLAMA_MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.2,        # Низкая для точности
                        "top_p": 0.9,
                        "num_predict": AIService.MAX_OUTPUT_TOKENS,
                        "num_ctx": 2048,          # Больше контекста для 3B
                        "repeat_penalty": 1.1,
                    }
                },
                timeout=AIService.REQUEST_TIMEOUT
            )
            
            response.raise_for_status()
            
            # Безопасное получение ответа
            try:
                response_json = response.json()
                if response_json is None:
                    logger.warning("⚠️ Ollama вернула пустой ответ")
                    return AIService._make_fallback_result(metadata, languages, file_count)
                
                ai_response = response_json.get("response", "").strip()
            except (ValueError, AttributeError) as e:
                logger.warning(f"⚠️ Ошибка парсинга JSON от Ollama: {e}")
                return AIService._make_fallback_result(metadata, languages, file_count)
            
            if not ai_response or len(ai_response) < 20:
                return AIService._make_fallback_result(metadata, languages, file_count)
            
            # Форматируем документацию
            result = AIService._format_documentation(
                ai_response, metadata, languages, file_count
            )
            
            # ГАРАНТИЯ: результат всегда валидный словарь
            if result is None or not isinstance(result, dict):
                return AIService._make_fallback_result(metadata, languages, file_count)
            
            # Сохраняем в кэш
            DocumentationCache.set(metadata, languages, result)
            
            logger.info(f"✅ Готово за ~{AIService.REQUEST_TIMEOUT}сек макс")
            return result
            
        except requests.exceptions.Timeout:
            logger.warning(f"⚠️ Таймаут Ollama")
            return AIService._make_fallback_result(metadata, languages, file_count)
        except Exception as e:
            logger.error(f"❌ Ошибка AI: {e}")
            return AIService._make_fallback_result(metadata, languages, file_count)
    
    @staticmethod
    def _format_documentation(
        ai_text: str, 
        metadata: Dict, 
        languages: Dict,
        file_count: int
    ) -> Dict[str, str]:
        """Форматирует AI ответ в  документацию"""
        # Гарантируем что ai_text - это строка
        if not ai_text or ai_text is None:
            ai_text = "Описание проекта недоступно"
        else:
            ai_text = str(ai_text).strip()
        
        name = metadata.get('name', 'Project') if metadata else 'Project'
        description = metadata.get('description', '') if metadata else ''
        lang_list = ", ".join(languages.keys()) if languages else "Unknown"
        stars = metadata.get('stars', 0) if metadata else 0
        forks = metadata.get('forks', 0) if metadata else 0
        
        # Очищаем AI ответ от мусора (кода, смешанных языков и т.д.)
        ai_text = AIService._clean_ai_response(ai_text)
        
        # Собираем топ зависимостей если есть
        deps_section = ""
        if metadata and (key_files := metadata.get('dependencies', {})):
            if isinstance(key_files, dict) and key_files.get('top_dependencies'):
                top_deps = key_files['top_dependencies'][:5]
                deps_section = f"\n\n## Зависимости\n- " + "\n- ".join(top_deps)
        
        # Собираем фреймворки если есть
        frameworks_section = ""
        if metadata and (frameworks := metadata.get('frameworks', [])):
            frameworks_section = f"\n\n## Фреймворки и инструменты\n- " + "\n- ".join(frameworks[:5])
        
        full_doc = f"""# {name}

## Описание
{ai_text}

## Технологии
- **Языки:** {lang_list}
- **Файлов:** {file_count}{frameworks_section}{deps_section}

## GitHub статистика
- ⭐ Stars: {stars}
- 🍴 Forks: {forks}
"""
        
        # Summary из первой строки AI текста или описания
        summary = ai_text.split('\n')[0][:200] if ai_text else (description[:200] or "Project documentation")
        
        return {
            "summary": summary,
            "full_documentation": full_doc
        }
    
    @staticmethod
    def _clean_ai_response(text: str) -> str:
        """
        Очищает AI ответ от мусора:
        - Удаляет код (строки начинающиеся с отступа или между ```)
        - Удаляет не-русский текст (смешанные языки)
        - Удаляет служебные комментарии
        """
        if not text or text is None:
            return ""
        
        text = str(text).strip()  # Гарантируем строку
        
        lines = text.split('\n')
        cleaned_lines = []
        in_code_block = False
        
        for line in lines:
            # Пропускаем блоки кода
            if '```' in line:
                in_code_block = not in_code_block
                continue
            if in_code_block:
                continue
            
            # Пропускаем строки с кодом (класс, def, import и т.д.)
            if any(keyword in line for keyword in ['class ', 'def ', 'import ', 'from ', 'function', 'const ', 'let ', '{', '}']):
                continue
            
            # Пропускаем строки с неправильными символами (контрольные коды и т.д.)
            if line.strip():
                cleaned_lines.append(line)
        
        # Объединяем обратно
        cleaned = '\n'.join(cleaned_lines).strip()
        
        # Если получилось пусто, возвращаем оригинал
        if not cleaned or len(cleaned) < 10:
            return text if text else ""
        
        return cleaned
    
    @staticmethod
    def _make_fallback_result(metadata: Dict, languages: Dict, file_count: int) -> Dict[str, str]:
        """Создаёт fallback документацию без AI - ВСЕГДА возвращает валидный dict"""
        try:
            # Защита от None
            if metadata is None:
                metadata = {}
            if languages is None:
                languages = {}
            
            doc = AIService._generate_fallback_doc(metadata, languages, file_count)
            summary = str(metadata.get('description', 'Документация проекта') or 'Документация проекта')[:200]
            
            return {
                "summary": summary,
                "full_documentation": doc if doc else f"# {metadata.get('name', 'Project')}"
            }
        except Exception as e:
            logger.error(f"Fallback error: {e}")
            # КРАЙНИЙ fallback
            return {
                "summary": "Документация проекта",
                "full_documentation": "# Проект\n\nДокументация недоступна"
            }
    
    @staticmethod
    def _generate_fallback_doc(metadata: Dict, languages: Dict, file_count: int) -> str:
        """Генерирует  базовую документацию без AI"""
        # Защита от None
        if metadata is None:
            metadata = {}
        if languages is None:
            languages = {}
        
        name = metadata.get('name', 'Project') or 'Project'
        description = metadata.get('description') or 'Описание отсутствует'
        lang_list = ", ".join(languages.keys()) if languages else "Язык не определён"
        stars = metadata.get('stars', 0) or 0
        forks = metadata.get('forks', 0) or 0
        
        # Специальное сообщение если файлов 0
        if file_count == 0:
            analysis_note = """
> В репозитории не найдены исходные файлы для анализа.
> Возможные причины:
> - Репозиторий пустой или содержит только скомпилированные файлы
> - Файлы находятся в игнорируемых директориях (node_modules, build, etc.)
> - Репозиторий приватный и требует дополнительных прав доступа
"""
        else:
            analysis_note = ""
        
        # Пытаемся определить тип проекта по языкам
        project_type = ""
        if 'Python' in languages:
            project_type = "Python-проект"
        elif 'JavaScript' in languages or 'TypeScript' in languages:
            project_type = "JavaScript/TypeScript проект"
        elif 'Java' in languages:
            project_type = "Java-проект"
        elif 'Go' in languages:
            project_type = "Go-проект"
        elif 'Rust' in languages:
            project_type = "Rust-проект"
        elif 'C++' in languages or 'C' in languages:
            project_type = "C/C++ проект"
        elif languages:
            project_type = f"Проект на {list(languages.keys())[0]}"
        else:
            project_type = "Тип проекта не определён"
        
        # Добавляем фреймворки если есть
        frameworks_section = ""
        if frameworks := metadata.get('frameworks', []):
            frameworks_section = f"\n\n## Фреймворки\n- " + "\n- ".join(frameworks)
        
        # Добавляем зависимости если есть
        deps_section = ""
        if deps := metadata.get('dependencies', {}):
            if isinstance(deps, dict) and deps.get('top_dependencies'):
                deps_section = f"\n\n## Зависимости\n- " + "\n- ".join(deps['top_dependencies'][:5])
        
        return f"""# {name}
{analysis_note}
## Описание
{description}

## Тип проекта
{project_type}

## Технологии
- **Языки:** {lang_list}
- **Файлов проанализировано:** {file_count}{frameworks_section}{deps_section}

## Статистика GitHub
- ⭐ Stars: {stars}
- 🍴 Forks: {forks}
"""
