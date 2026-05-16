import pytest


@pytest.mark.integration
def test_admin_users_forbidden_for_user(client, user_headers):
    r = client.get("/api/v1/admin/users", headers=user_headers)
    assert r.status_code == 403


@pytest.mark.integration
def test_admin_users_ok_for_admin(client, admin_headers):
    r = client.get("/api/v1/admin/users", headers=admin_headers)
    assert r.status_code == 200
    assert isinstance(r.json(), list)
