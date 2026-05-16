import io

import pytest


@pytest.mark.integration
def test_upload_list_download_delete_file(client, user_headers, monkeypatch):
    from app.routers import files as files_router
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
        json={"name": "f", "url": "https://github.com/octocat/Hello-World"},
        headers=user_headers,
    )
    rid = r.json()["id"]

    files = {"uploaded_file": ("a.txt", io.BytesIO(b"hi"), "text/plain")}
    r = client.post(
        f"/api/v1/repositories/{rid}/files",
        headers=user_headers,
        files=files,
    )
    assert r.status_code == 201, r.text
    fid = r.json()["file"]["id"]

    r = client.get(f"/api/v1/repositories/{rid}/files", headers=user_headers)
    assert r.status_code == 200
    assert len(r.json()) >= 1

    r = client.get(
        f"/api/v1/repositories/{rid}/files/{fid}/download",
        headers=user_headers,
    )
    assert r.status_code == 200
    assert "download_url" in r.json()

    r = client.delete(
        f"/api/v1/repositories/{rid}/files/{fid}",
        headers=user_headers,
    )
    assert r.status_code == 204


@pytest.mark.integration
def test_upload_wrong_content_type(client, user_headers, monkeypatch):
    from app.services.storage_service import StorageService

    monkeypatch.setattr(
        StorageService,
        "upload_file_bytes",
        staticmethod(lambda content, storage_key, content_type: None),
    )

    r = client.post(
        "/api/v1/repositories/",
        json={"name": "x", "url": "https://github.com/octocat/Spoon-Knife"},
        headers=user_headers,
    )
    rid = r.json()["id"]
    files = {"uploaded_file": ("a.exe", io.BytesIO(b"x"), "application/octet-stream")}
    r = client.post(
        f"/api/v1/repositories/{rid}/files",
        headers=user_headers,
        files=files,
    )
    assert r.status_code == 400
