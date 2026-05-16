from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class RepositoryFileResponse(BaseModel):
    id: UUID
    repository_id: UUID
    owner_id: UUID
    original_filename: str
    content_type: str
    size_bytes: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PresignedDownloadResponse(BaseModel):
    file_id: UUID
    download_url: str
    expires_in_seconds: int


class UploadResponse(BaseModel):
    file: RepositoryFileResponse
