import io

import pytest


@pytest.mark.integration
def test_upload_storage_failure_502(client, user_headers, monkeypatch):
    from app.services.storage_service import StorageService

    def _fail(**_kwargs):
        raise RuntimeError("down")

    monkeypatch.setattr(StorageService, "upload_file_bytes", staticmethod(_fail))

    r = client.post(
        "/api/v1/repositories/",
        json={"name": "s", "url": "https://github.com/octocat/Hello-World"},
        headers=user_headers,
    )
    rid = r.json()["id"]
    files = {"uploaded_file": ("a.txt", io.BytesIO(b"x"), "text/plain")}
    r = client.post(
        f"/api/v1/repositories/{rid}/files",
        headers=user_headers,
        files=files,
    )
    assert r.status_code == 502
