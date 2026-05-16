"""
SEO-роутер: sitemap.xml, robots.txt, JSON-LD structured data
"""
from fastapi import APIRouter
from fastapi.responses import Response
from datetime import datetime

router = APIRouter()

SITE_URL = "http://localhost:5173"

@router.get("/robots.txt", include_in_schema=False)
async def robots_txt():
    content = f"""User-agent: *
Allow: /
Disallow: /login
Disallow: /register
Disallow: /dashboard
Disallow: /admin
Disallow: /api/
Disallow: /docs
Disallow: /redoc

Sitemap: {SITE_URL}/sitemap.xml
"""
    return Response(content=content, media_type="text/plain")


@router.get("/sitemap.xml", include_in_schema=False)
async def sitemap_xml():
    today = datetime.utcnow().strftime("%Y-%m-%d")
    content = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:schemaLocation="http://www.sitemaps.org/schemas/sitemap/0.9
        http://www.sitemaps.org/schemas/sitemap/0.9/sitemap.xsd">
  <url>
    <loc>{SITE_URL}/</loc>
    <lastmod>{today}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>1.0</priority>
  </url>
</urlset>"""
    return Response(content=content, media_type="application/xml")


@router.get("/structured-data/organization", include_in_schema=False)
async def json_ld_organization():
    data = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": "AI Doc Generator",
        "description": (
            "Платформа для автоматической генерации документации к "
            "GitHub-репозиториям с использованием искусственного интеллекта."
        ),
        "applicationCategory": "DeveloperApplication",
        "operatingSystem": "Web",
        "offers": {
            "@type": "Offer",
            "price": "0",
            "priceCurrency": "USD"
        },
        "url": SITE_URL,
        "featureList": [
            "Анализ GitHub-репозиториев",
            "Автогенерация документации с помощью LLM",
            "Поддержка Python и Java",
            "Хранение файлов в S3/MinIO",
        ],
    }
    import json
    return Response(content=json.dumps(data, ensure_ascii=False, indent=2),
                    media_type="application/ld+json")
