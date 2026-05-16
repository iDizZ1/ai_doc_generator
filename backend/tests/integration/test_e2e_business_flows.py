import io

import pytest


@pytest.mark.e2e
def test_e2e_auth_login_logout_refresh(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "e2e_auth@example.com",
            "password": "password123",
            "full_name": "E2E Auth",
        },
    )
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "e2e_auth@example.com", "password": "password123"},
    )
    assert r.status_code == 200
    token = r.json().get("access_token")
    assert token
    headers = {"Authorization": f"Bearer {token}"}

    r = client.get("/api/v1/auth/me", headers=headers)
    assert r.status_code == 200

    r = client.post("/api/v1/auth/logout", headers=headers)
    assert r.status_code == 200

    r = client.post("/api/v1/auth/refresh")
    assert r.status_code == 401


@pytest.mark.e2e
def test_e2e_repositories_crud_by_role(client, user_headers, admin_headers):
    body = {"name": "e2e_repo", "url": "https://github.com/octocat/Hello-World"}
    r = client.post("/api/v1/repositories/", json=body, headers=user_headers)
    assert r.status_code == 201, r.text
    rid = r.json()["id"]

    r = client.put(f"/api/v1/repositories/{rid}", json={"name": "e2e_repo2"}, headers=user_headers)
    assert r.status_code == 200

    r = client.get(f"/api/v1/repositories/{rid}", headers=user_headers)
    assert r.status_code == 200

    r = client.delete(f"/api/v1/repositories/{rid}", headers=user_headers)
    assert r.status_code == 204

    r = client.get("/api/v1/admin/users", headers=admin_headers)
    assert r.status_code == 200


@pytest.mark.e2e
def test_e2e_repositories_filters_sort_pagination(client, user_headers):
    urls = [
        "https://github.com/octocat/Hello-World",
        "https://github.com/octocat/Spoon-Knife",
        "https://github.com/microsoft/vscode",
    ]
    for i, url in enumerate(urls):
        r = client.post(
            "/api/v1/repositories/",
            json={"name": f"e2e_{i}", "url": url, "language": "TypeScript" if i == 2 else "Other"},
            headers=user_headers,
        )
        assert r.status_code == 201, r.text

    r = client.get(
        "/api/v1/repositories/?page=1&page_size=1&sort_by=name&sort_order=asc&language=Other&search=e2e_",
        headers=user_headers,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["page"] == 1
    assert body["page_size"] == 1
    assert body["total"] >= 1
    assert len(body["repositories"]) == 1


@pytest.mark.e2e
def test_e2e_files_upload_download_delete_with_storage_mock(client, user_headers, monkeypatch):
    from app.services.storage_service import StorageService

    monkeypatch.setattr(
        StorageService,
        "upload_file_bytes",
        staticmethod(lambda content, storage_key, content_type: None),
    )
    monkeypatch.setattr(
        StorageService,
        "get_presigned_download_url",
        staticmethod(lambda storage_key: "https://example.com/presigned"),
    )
    monkeypatch.setattr(
        StorageService,
        "delete_file",
        staticmethod(lambda storage_key: None),
    )

    r = client.post(
        "/api/v1/repositories/",
        json={"name": "e2e_files", "url": "https://github.com/octocat/Hello-World"},
        headers=user_headers,
    )
    assert r.status_code == 201, r.text
    rid = r.json()["id"]

    files = {"uploaded_file": ("a.txt", io.BytesIO(b"hi"), "text/plain")}
    r = client.post(
        f"/api/v1/repositories/{rid}/files",
        headers=user_headers,
        files=files,
    )
    assert r.status_code == 201, r.text
    fid = r.json()["file"]["id"]

    r = client.get(f"/api/v1/repositories/{rid}/files/{fid}/download", headers=user_headers)
    assert r.status_code == 200
    assert "download_url" in r.json()

    r = client.delete(f"/api/v1/repositories/{rid}/files/{fid}", headers=user_headers)
    assert r.status_code == 204


@pytest.mark.e2e
def test_e2e_external_api_ok_and_failure(client, monkeypatch):
    from app.routers import github_stats as gs
    from app.services.github_api_service import GitHubRepoStats

    def ok(owner, repo):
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

    monkeypatch.setattr(gs.github_api_service, "get_repo_stats", ok)
    r = client.get("/api/v1/github/repo-stats?owner=o&repo=r")
    assert r.status_code == 200

    def fail(_owner, _repo):
        raise ConnectionError("github недоступен")

    monkeypatch.setattr(gs.github_api_service, "get_repo_stats", fail)
    r = client.get("/api/v1/github/repo-stats?owner=o&repo=r")
    assert r.status_code == 503

