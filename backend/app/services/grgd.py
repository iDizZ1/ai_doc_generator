# backend/app/services/ai_service.py
import requests
import json
import logging
from typing import Dict
from app.core.config import settings

logger = logging.getLogger(__name__)


class AIService:
    """Сервис для работы с Ollama"""
    
    @staticmethod
    def is_ollama_available() -> bool:
        """Проверяет доступность Ollama"""
        try:
            response = requests.get(
                f"{settings.OLLAMA_BASE_URL}/api/tags",
                timeout=5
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
        """Генерирует документацию """
        
        lang_list = ", ".join(languages.keys()) if languages else "Unknown"
        
        prompt = f"""Project: {metadata.get('name', 'Project')}
Описание: {metadata.get('description', 'No description')}
Языки: {lang_list}
Файлы: {project_structure.get('file_count', 0)}

1️. ЧТО ДЕЛАЕТ ПРОЕКТ?
Напиши краткое описание (2-4 предложения) о назначении проекта.

2️. АРХИТЕКТУРА И СТРУКТУРА
Объясни структуру папок и главные компоненты:
{json.dumps(project_structure, indent=2, ensure_ascii=False)}

3️. ОСНОВНЫЕ КЛАССЫ И ФУНКЦИИ
На основе этих файлов:
{list(key_files.keys())}

Опиши:
- Главные классы
- Ключевые методы
- Назначение каждого компонента

4️ КАК СОБРАТЬ И ЗАПУСТИТЬ
- Зависимости
- Команды build
- Команды запуска
- Требуемые переменные окружения

5️. ПРИМЕРЫ ИСПОЛЬЗОВАНИЯ
Дай 2-3 практических примера

6️. ВОЗМОЖНЫЕ ПРОБЛЕМЫ И РЕШЕНИЯ
Укажи возможные ошибки и как их решить
"""      
        try:
            logger.info(f"🤖 Генерируем документацию ({settings.OLLAMA_MODEL})...")
            
            response = requests.post(
                f"{settings.OLLAMA_BASE_URL}/api/generate",
                json={
                    "model": settings.OLLAMA_MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "temperature": 0.7,
                    "top_p": 0.9,
                },
                timeout=1500  
            )
            
            response.raise_for_status()
            full_doc = response.json().get("response", "")
            
            if not full_doc or len(full_doc) < 30:
                full_doc = f"# {metadata.get('name')}\n\n{full_doc or 'Documentation generation timeout'}"
            
            logger.info(f"✅ Генерирована документация ({len(full_doc)} символов)")
            
            # ✅ Резюме - просто первые 300 символов (БЕЗ дополнительного вызова AI!)
            summary = full_doc[:300].split('\n')[0] or metadata.get('description', 'Project documentation')
            
            return {
                "summary": summary,
                "full_documentation": full_doc
            }
            
        except requests.exceptions.Timeout:
            logger.error(f"⏱️ Ollama не ответила за 30 сек")
            raise Exception("Ollama timeout")
        except Exception as e:
            logger.error(f"❌ Ошибка: {str(e)}")
            raise
