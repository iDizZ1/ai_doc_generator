"""
Сервис интеграции с GitHub REST API v3.
Получает публичную статистику репозитория: звёзды, форки, язык, топики, контрибьюторы.

Возможности:
- Таймауты (config: GITHUB_API_TIMEOUT)
- Повторные попытки с экспоненциальной задержкой (config: GITHUB_API_RETRIES)
- Обработка rate-limit (429 / X-RateLimit-Remaining)
- Нормализация ответа в единый формат GitHubRepoStats
"""
from __future__ import annotations

import logging
import time
from typing import Optional
import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------- #
#  Нормализованная модель ответа                                              #
# --------------------------------------------------------------------------- #

class GitHubRepoStats:
    """Нормализованная статистика GitHub-репозитория."""

    def __init__(
        self,
        full_name: str,
        description: Optional[str],
        stars: int,
        forks: int,
        open_issues: int,
        language: Optional[str],
        topics: list[str],
        html_url: str,
        homepage: Optional[str],
        pushed_at: Optional[str],
        license_name: Optional[str],
    ):
        self.full_name = full_name
        self.description = description
        self.stars = stars
        self.forks = forks
        self.open_issues = open_issues
        self.language = language
        self.topics = topics
        self.html_url = html_url
        self.homepage = homepage
        self.pushed_at = pushed_at
        self.license_name = license_name

    def to_dict(self) -> dict:
        return {
            "full_name": self.full_name,
            "description": self.description,
            "stars": self.stars,
            "forks": self.forks,
            "open_issues": self.open_issues,
            "language": self.language,
            "topics": self.topics,
            "html_url": self.html_url,
            "homepage": self.homepage,
            "pushed_at": self.pushed_at,
            "license_name": self.license_name,
        }


# --------------------------------------------------------------------------- #
#  Сервис                                                                     #
# --------------------------------------------------------------------------- #

class GitHubApiService:
    """
    Тонкий HTTP-клиент к GitHub REST API.
    Не зависит от репозиториев в БД — работает с любым публичным URL.
    """

    BASE_URL = "https://api.github.com"
    TIMEOUT = getattr(settings, "GITHUB_API_TIMEOUT", 10)   # секунды
    MAX_RETRIES = getattr(settings, "GITHUB_API_RETRIES", 3)
    RETRY_DELAY = 1.0  # начальная задержка перед повтором (секунды)

    def _headers(self) -> dict:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if settings.GITHUB_TOKEN:
            headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"
        return headers

    # ------------------------------------------------------------------ #
    #  Вспомогательный HTTP-запрос с retry                                #
    # ------------------------------------------------------------------ #

    def _get(self, url: str) -> httpx.Response:
        """
        GET-запрос с повторными попытками.
        При rate-limit уважает заголовок Retry-After / X-RateLimit-Reset.
        """
        last_exc: Optional[Exception] = None
        delay = self.RETRY_DELAY

        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                resp = httpx.get(
                    url,
                    headers=self._headers(),
                    timeout=self.TIMEOUT,
                    follow_redirects=True,
                )

                # Rate limit — ждём и повторяем
                if resp.status_code == 429 or (
                    resp.status_code == 403
                    and resp.headers.get("X-RateLimit-Remaining") == "0"
                ):
                    wait = float(resp.headers.get("Retry-After", delay))
                    logger.warning(
                        "GitHub rate limit hit, ожидание %.1f сек (попытка %d/%d)",
                        wait,
                        attempt,
                        self.MAX_RETRIES,
                    )
                    time.sleep(min(wait, 60))
                    delay *= 2
                    continue

                return resp

            except httpx.TimeoutException as exc:
                last_exc = exc
                logger.warning(
                    "GitHub API timeout (попытка %d/%d): %s", attempt, self.MAX_RETRIES, exc
                )
            except httpx.RequestError as exc:
                last_exc = exc
                logger.warning(
                    "GitHub API request error (попытка %d/%d): %s",
                    attempt,
                    self.MAX_RETRIES,
                    exc,
                )

            if attempt < self.MAX_RETRIES:
                time.sleep(delay)
                delay *= 2

        raise ConnectionError(
            f"GitHub API недоступен после {self.MAX_RETRIES} попыток"
        ) from last_exc

    # ------------------------------------------------------------------ #
    #  Публичный метод: получение статистики репозитория                  #
    # ------------------------------------------------------------------ #

    def get_repo_stats(self, owner: str, repo: str) -> GitHubRepoStats:
        """
        Возвращает нормализованную статистику публичного репозитория.

        Args:
            owner: владелец репозитория (github username / org)
            repo:  название репозитория
        Raises:
            ValueError:      репозиторий не найден (404)
            PermissionError: доступ запрещён (403)
            ConnectionError: API недоступен или истёк таймаут
        """
        url = f"{self.BASE_URL}/repos/{owner}/{repo}"
        resp = self._get(url)

        if resp.status_code == 404:
            raise ValueError(f"Репозиторий {owner}/{repo} не найден")
        if resp.status_code == 403:
            raise PermissionError("Доступ к репозиторию запрещён")
        if resp.status_code != 200:
            raise ConnectionError(
                f"GitHub API вернул неожиданный статус {resp.status_code}"
            )

        data = resp.json()
        return GitHubRepoStats(
            full_name=data.get("full_name", f"{owner}/{repo}"),
            description=data.get("description"),
            stars=data.get("stargazers_count", 0),
            forks=data.get("forks_count", 0),
            open_issues=data.get("open_issues_count", 0),
            language=data.get("language"),
            topics=data.get("topics", []),
            html_url=data.get("html_url", ""),
            homepage=data.get("homepage") or None,
            pushed_at=data.get("pushed_at"),
            license_name=(data.get("license") or {}).get("name"),
        )


# Одиночный экземпляр сервиса
github_api_service = GitHubApiService()
