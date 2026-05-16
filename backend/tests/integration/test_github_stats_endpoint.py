import pytest

from app.services.github_api_service import GitHubRepoStats


@pytest.mark.integration
def test_repo_stats_ok(client, monkeypatch):
    from app.routers import github_stats as gs

    def fake(owner, repo):
        return GitHubRepoStats(
            full_name=f"{owner}/{repo}",
            description=None,
            stars=1,
            forks=0,
            open_issues=0,
            language="Go",
            topics=[],
            html_url="https://github.com/o/r",
            homepage=None,
            pushed_at=None,
            license_name=None,
        )

    monkeypatch.setattr(gs.github_api_service, "get_repo_stats", fake)
    r = client.get("/api/v1/github/repo-stats?owner=o&repo=r")
    assert r.status_code == 200
    assert r.json()["stars"] == 1


@pytest.mark.integration
def test_repo_stats_validation(client):
    r = client.get("/api/v1/github/repo-stats?owner=bad/name&repo=r")
    assert r.status_code == 422


@pytest.mark.integration
def test_repo_stats_external_unavailable_503(client, monkeypatch):
    from app.routers import github_stats as gs

    def boom(_owner, _repo):
        raise ConnectionError("github недоступен")

    monkeypatch.setattr(gs.github_api_service, "get_repo_stats", boom)
    r = client.get("/api/v1/github/repo-stats?owner=o&repo=r")
    assert r.status_code == 503
