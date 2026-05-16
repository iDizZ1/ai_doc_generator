import pytest


@pytest.mark.e2e
def test_login_refresh_flow(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "sess@example.com",
            "password": "password123",
            "full_name": "Session User",
        },
    )
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "sess@example.com", "password": "password123"},
    )
    assert r.status_code == 200
    assert r.json().get("access_token")

    r2 = client.post("/api/v1/auth/refresh")
    assert r2.status_code == 200
    assert r2.json().get("access_token")
