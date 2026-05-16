import pytest

from app.services.repository_service import RepositoryService


@pytest.mark.unit
def test_validate_github_url_ok():
    assert RepositoryService.validate_github_url("https://github.com/org/repo")
    assert RepositoryService.validate_github_url("http://github.com/a/b")


@pytest.mark.unit
def test_validate_github_url_bad():
    assert not RepositoryService.validate_github_url("https://gitlab.com/a/b")
    assert not RepositoryService.validate_github_url("not-a-url")
    assert not RepositoryService.validate_github_url("")
