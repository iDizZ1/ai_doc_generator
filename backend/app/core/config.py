# backend/app/core/config.py
from pydantic import Field
from pydantic_settings import BaseSettings
from typing import List, Optional
import os

class Settings(BaseSettings):
    """
    Настройки приложения
    """
    # Основные настройки
    PROJECT_NAME: str = "AI Doc Generator"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # БД
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: str = "5432"
    POSTGRES_DB: str
    POSTGRES_TEST_DB: Optional[str] = None

    # Безопасность
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    AUTH_COOKIE_SECURE: bool = False
    
    # CORS: в .env задавайте через запятую, например:
    # BACKEND_CORS_ORIGINS=http://localhost:5173,http://localhost:8080
    #
    # Важно: pydantic-settings для типов list[...] пытается парсить JSON,
    # поэтому храним строку и парсим сами в свойстве `cors_origins`.
    BACKEND_CORS_ORIGINS: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost,http://127.0.0.1"
    )

    @property
    def cors_origins(self) -> List[str]:
        parts = [x.strip() for x in (self.BACKEND_CORS_ORIGINS or "").split(",") if x.strip()]
        return parts or [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5174",
            "http://localhost",
            "http://127.0.0.1",
        ]
    
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "stable-code:3b" 
    OLLAMA_TIMEOUT: int = 300  

    GITHUB_TOKEN: Optional[str] = None  
    GITHUB_API_RATE_LIMIT: int = 60 
    MAX_REPO_SIZE_MB: int = 100  

    TEMP_DIR: str = os.path.join(os.path.expanduser("~"), ".ai_doc_gen", "repos")

    # Object Storage (S3/MinIO)
    S3_ENDPOINT_URL: Optional[str] = None
    S3_REGION: str = "us-east-1"
    S3_ACCESS_KEY_ID: Optional[str] = None
    S3_SECRET_ACCESS_KEY: Optional[str] = None
    S3_BUCKET_NAME: str = "ai-doc-generator"
    S3_PRESIGNED_URL_EXPIRE_SECONDS: int = 600

    # Upload ограничения
    FILE_MAX_SIZE_MB: int = 10
    FILE_ALLOWED_CONTENT_TYPES: str = (
        "application/pdf,text/plain,text/markdown,application/json,text/csv"
    )

    # GitHub публичный API (сторонняя интеграция)
    GITHUB_API_TIMEOUT: int = 10      # секунды на запрос
    GITHUB_API_RETRIES: int = 3       # количество повторных попыток

    
    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
