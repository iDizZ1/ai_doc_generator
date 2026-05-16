import boto3
from botocore.client import Config

from app.core.config import settings


class StorageService:
    @staticmethod
    def _build_client():
        if not settings.S3_ACCESS_KEY_ID or not settings.S3_SECRET_ACCESS_KEY:
            raise ValueError("S3 credentials are not configured")

        return boto3.client(
            "s3",
            endpoint_url=settings.S3_ENDPOINT_URL,
            region_name=settings.S3_REGION,
            aws_access_key_id=settings.S3_ACCESS_KEY_ID,
            aws_secret_access_key=settings.S3_SECRET_ACCESS_KEY,
            config=Config(signature_version="s3v4"),
        )

    @staticmethod
    def upload_file_bytes(content: bytes, storage_key: str, content_type: str) -> None:
        client = StorageService._build_client()
        client.put_object(
            Bucket=settings.S3_BUCKET_NAME,
            Key=storage_key,
            Body=content,
            ContentType=content_type,
        )

    @staticmethod
    def delete_file(storage_key: str) -> None:
        client = StorageService._build_client()
        client.delete_object(Bucket=settings.S3_BUCKET_NAME, Key=storage_key)

    @staticmethod
    def get_presigned_download_url(storage_key: str) -> str:
        client = StorageService._build_client()
        return client.generate_presigned_url(
            "get_object",
            Params={"Bucket": settings.S3_BUCKET_NAME, "Key": storage_key},
            ExpiresIn=settings.S3_PRESIGNED_URL_EXPIRE_SECONDS,
        )

    @staticmethod
    def get_allowed_content_types() -> set[str]:
        return {
            item.strip()
            for item in settings.FILE_ALLOWED_CONTENT_TYPES.split(",")
            if item.strip()
        }
