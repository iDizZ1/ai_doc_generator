# app/database/connection.py
import os

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

_testing = os.getenv("TESTING") == "1"
if _testing:
    _explicit = os.getenv("TEST_DATABASE_URL")
    if _explicit:
        _database_url = _explicit
    else:
        _test_db = os.getenv("POSTGRES_TEST_DB") or (
            settings.POSTGRES_TEST_DB or f"{settings.POSTGRES_DB}_test"
        )
        _database_url = (
            f"postgresql://{settings.POSTGRES_USER}:{settings.POSTGRES_PASSWORD}"
            f"@{settings.POSTGRES_SERVER}:{settings.POSTGRES_PORT}/{_test_db}"
        )
else:
    _database_url = settings.DATABASE_URL

engine = create_engine(
    _database_url,
    pool_pre_ping=True,
    echo=not _testing,
)

# Создаем фабрику сессий
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Базовый класс для моделей
Base = declarative_base()

def get_db():
    """
    Dependency для получения сессии БД.
    Используется в FastAPI endpoints.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
