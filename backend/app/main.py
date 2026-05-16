# backend/app/main.py
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.logging_config import setup_logging
from app.routers import auth, repositories, analysis, admin, files
from app.routers.seo import router as seo_router
from app.routers.github_stats import router as github_stats_router

# Настраиваем логирование
setup_logging()

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
    expose_headers=["Content-Disposition"],
)

@app.get("/")
async def root():
    return {
        "message": "AI Doc Generator API",
        "version": settings.VERSION,
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.get("/health/ollama")
async def ollama_health():
    from app.services.ai_service import AIService
    is_available = AIService.is_ollama_available()
    return {
        "ollama_available": is_available,
        "model": settings.OLLAMA_MODEL,
        "base_url": settings.OLLAMA_BASE_URL
    }

app.include_router(
    auth.router,
    prefix=f"{settings.API_V1_STR}/auth",
    tags=["Аутентификация"]
)

app.include_router(
    repositories.router,
    prefix=f"{settings.API_V1_STR}/repositories",
    tags=["Репозитории"]
)

app.include_router(
    analysis.router,
    prefix=f"{settings.API_V1_STR}/analysis",
    tags=["Анализ кода"]
)

app.include_router(
    admin.router,
    prefix=f"{settings.API_V1_STR}/admin",
    tags=["Администрирование"]
)

app.include_router(
    files.router,
    prefix=f"{settings.API_V1_STR}",
    tags=["Файлы"]
)

# SEO: sitemap.xml, robots.txt, structured data (JSON-LD)
app.include_router(seo_router)

# Сторонний API: GitHub публичная статистика
app.include_router(
    github_stats_router,
    prefix=f"{settings.API_V1_STR}/github",
    tags=["GitHub API"],
)


# ─── глобальный обработчик 404 ────────────────────────────────────────────
@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    return JSONResponse(
        status_code=404,
        content={"detail": "Ресурс не найден", "path": str(request.url.path)},
    )


# ─── глобальный обработчик 403 ────────────────────────────────────────────
@app.exception_handler(403)
async def forbidden_handler(request: Request, exc):
    return JSONResponse(
        status_code=403,
        content={"detail": "Доступ запрещён", "path": str(request.url.path)},
    )
