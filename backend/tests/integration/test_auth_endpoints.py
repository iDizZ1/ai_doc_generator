import pytest


@pytest.mark.integration
def test_register_login_me_logout(client, user_headers):
    r = client.get("/api/v1/auth/me", headers=user_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["email"] == "lab_user@example.com"
    assert body["role"] == "user"

    r = client.post("/api/v1/auth/logout", headers=user_headers)
    assert r.status_code == 200


@pytest.mark.integration
def test_register_duplicate_email(client):
    payload = {
        "email": "dup@example.com",
        "password": "password123",
        "full_name": "A B",
    }
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    r = client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 400
    assert "email" in r.json()["detail"].lower() or "существует" in r.json()["detail"]


@pytest.mark.integration
def test_register_short_password_validation(client):
    r = client.post(
        "/api/v1/auth/register",
        json={
            "email": "short@example.com",
            "password": "short",
            "full_name": "A B",
        },
    )
    assert r.status_code == 422


@pytest.mark.integration
def test_login_invalid_credentials(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "log@example.com",
            "password": "password123",
            "full_name": "Xy",
        },
    )
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "log@example.com", "password": "wrongpassword"},
    )
    assert r.status_code == 401


@pytest.mark.integration
def test_me_without_token(client):
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 403 or r.status_code == 401


@pytest.mark.integration
def test_refresh_without_cookie(client):
    r = client.post("/api/v1/auth/refresh")
    assert r.status_code == 401
