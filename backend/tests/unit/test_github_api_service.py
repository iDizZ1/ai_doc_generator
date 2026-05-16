from unittest.mock import MagicMock

import httpx
import pytest

from app.services.github_api_service import GitHubApiService, GitHubRepoStats


@pytest.mark.unit
def test_get_repo_stats_success(monkeypatch):
    import app.services.github_api_service as mod

    svc = GitHubApiService()

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "full_name": "o/r",
        "description": "d",
        "stargazers_count": 5,
        "forks_count": 2,
        "open_issues_count": 1,
        "language": "Python",
        "topics": ["t"],
        "html_url": "https://github.com/o/r",
        "homepage": "",
        "pushed_at": None,
        "license": {"name": "MIT"},
    }

    monkeypatch.setattr(mod.httpx, "get", lambda *a, **k: mock_resp)

    out = svc.get_repo_stats("o", "r")
    assert isinstance(out, GitHubRepoStats)
    assert out.stars == 5
    assert out.to_dict()["language"] == "Python"


@pytest.mark.unit
def test_get_repo_stats_404(monkeypatch):
    import app.services.github_api_service as mod

    svc = GitHubApiService()
    mock_resp = MagicMock(status_code=404)
    monkeypatch.setattr(mod.httpx, "get", lambda *a, **k: mock_resp)
    with pytest.raises(ValueError, match="не найден"):
        svc.get_repo_stats("x", "y")


@pytest.mark.unit
def test_get_repo_stats_connection_error(monkeypatch):
    import app.services.github_api_service as mod

    svc = GitHubApiService()
    monkeypatch.setattr(mod.time, "sleep", lambda *_a, **_k: None)
    monkeypatch.setattr(
        mod.httpx,
        "get",
        MagicMock(side_effect=httpx.TimeoutException("timeout")),
    )
    with pytest.raises(ConnectionError):
        svc.get_repo_stats("o", "r")
