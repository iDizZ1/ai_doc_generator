import re
from fastapi import APIRouter, HTTPException, Query, status

from app.services.github_api_service import github_api_service

router = APIRouter()

_SAFE_PATTERN = re.compile(r"^[a-zA-Z0-9_.\-]{1,100}$")


def _validate_segment(value: str, field: str) -> None:
    if not _SAFE_PATTERN.match(value):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Недопустимые символы в поле '{field}'",
        )


@router.get(
    "/repo-stats",
    summary="Статистика GitHub-репозитория",
    description=(
        "Запрашивает публичную статистику репозитория через GitHub REST API: "
        "звёзды, форки, открытые issues, язык, топики, лицензию."
    ),
    tags=["GitHub API"],
)
async def get_github_repo_stats(
    owner: str = Query(..., min_length=1, max_length=100, description="Владелец репозитория"),
    repo: str = Query(..., min_length=1, max_length=100, description="Название репозитория"),
):
    _validate_segment(owner, "owner")
    _validate_segment(repo, "repo")

    try:
        stats = github_api_service.get_repo_stats(owner, repo)
        return stats.to_dict()

    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))

    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))

    except ConnectionError as exc:
        # Graceful degradation: сообщаем клиенту, что внешний API недоступен
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        )
