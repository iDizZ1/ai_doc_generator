import pytest


@pytest.mark.integration
def test_repositories_crud_and_list_shape(client, user_headers):
    create = {
        "name": "demo",
        "url": "https://github.com/microsoft/vscode",
        "description": "d",
        "language": "TypeScript",
    }
    r = client.post("/api/v1/repositories/", json=create, headers=user_headers)
    assert r.status_code == 201, r.text
    repo = r.json()
    assert repo["name"] == "demo"
    assert "id" in repo
    rid = repo["id"]

    r = client.get("/api/v1/repositories/", headers=user_headers)
    assert r.status_code == 200
    data = r.json()
    assert "repositories" in data and "total" in data and "page" in data
    assert data["total"] >= 1

    r = client.get(f"/api/v1/repositories/{rid}", headers=user_headers)
    assert r.status_code == 200

    r = client.put(
        f"/api/v1/repositories/{rid}",
        json={"name": "demo2"},
        headers=user_headers,
    )
    assert r.status_code == 200
    assert r.json()["name"] == "demo2"

    r = client.delete(f"/api/v1/repositories/{rid}", headers=user_headers)
    assert r.status_code == 204


@pytest.mark.integration
def test_repository_invalid_url(client, user_headers):
    r = client.post(
        "/api/v1/repositories/",
        json={
            "name": "bad",
            "url": "https://example.com/x",
        },
        headers=user_headers,
    )
    assert r.status_code == 400


@pytest.mark.integration
def test_repository_pagination_and_sort(client, user_headers):
    for i, url in enumerate(
        [
            "https://github.com/octocat/Hello-World",
            "https://github.com/octocat/Spoon-Knife",
        ]
    ):
        r = client.post(
            "/api/v1/repositories/",
            json={"name": f"r{i}", "url": url},
            headers=user_headers,
        )
        assert r.status_code == 201, r.text

    r = client.get(
        "/api/v1/repositories/?page=1&page_size=1&sort_by=name&sort_order=asc",
        headers=user_headers,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["page_size"] == 1
    assert len(body["repositories"]) == 1
    assert body["total_pages"] >= 2


@pytest.mark.integration
def test_repository_date_range_invalid(client, user_headers):
    r = client.get(
        "/api/v1/repositories/?created_from=2099-01-01T00:00:00Z&created_to=2000-01-01T00:00:00Z",
        headers=user_headers,
    )
    assert r.status_code == 422


@pytest.mark.integration
def test_repository_duplicate_url_same_user(client, user_headers):
    body = {"name": "a", "url": "https://github.com/octocat/Hello-World"}
    assert client.post("/api/v1/repositories/", json=body, headers=user_headers).status_code == 201
    r = client.post("/api/v1/repositories/", json=body, headers=user_headers)
    assert r.status_code == 400


@pytest.mark.e2e
def test_repository_isolation_between_users(client):
    r = client.post(
        "/api/v1/auth/register",
        json={
            "email": "iso_a@example.com",
            "password": "password123",
            "full_name": "User A",
        },
    )
    assert r.status_code == 201, r.text

    r = client.post(
        "/api/v1/auth/login",
        json={"email": "iso_a@example.com", "password": "password123"},
    )
    assert r.status_code == 200, r.text
    ta = r.json()["access_token"]
    h1 = {"Authorization": f"Bearer {ta}"}
    r = client.post(
        "/api/v1/repositories/",
        json={"name": "x", "url": "https://github.com/octocat/Spoon-Knife"},
        headers=h1,
    )
    assert r.status_code == 201, r.text
    rid = r.json()["id"]

    r = client.post(
        "/api/v1/auth/register",
        json={
            "email": "iso_b@example.com",
            "password": "password123",
            "full_name": "User B",
        },
    )
    assert r.status_code == 201, r.text

    r = client.post(
        "/api/v1/auth/login",
        json={"email": "iso_b@example.com", "password": "password123"},
    )
    assert r.status_code == 200, r.text
    tb = r.json()["access_token"]
    h2 = {"Authorization": f"Bearer {tb}"}

    r = client.get(f"/api/v1/repositories/{rid}", headers=h2)
    assert r.status_code == 404
