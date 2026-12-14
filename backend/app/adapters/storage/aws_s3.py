"""Optional AWS S3 storage adapter (deferred extension when AWS account is available)."""

from typing import Tuple

from fastapi import HTTPException, UploadFile, status

from app.adapters.base import StoragePort
from app.adapters.storage.validation import validate_upload
from app.core.config import get_settings


class S3StorageAdapter(StoragePort):
    """Amazon S3 implementation kept for future AWS re-integration."""

    def __init__(self) -> None:
        self.settings = get_settings()
        try:
            import boto3
        except ImportError as exc:
            raise RuntimeError("boto3 is required when STORAGE_PROVIDER='aws'.") from exc
        self._s3 = boto3.client("s3", region_name=self.settings.aws_region)

    async def validate_and_store(
        self,
        upload: UploadFile,
        user_id: str,
        folder: str,
    ) -> Tuple[str, str, int, str, bytes]:
        storage_key, safe_name, size_bytes, content_type, data = await validate_upload(
            upload, user_id, folder, self.settings
        )
        self._s3.put_object(
            Bucket=self.settings.s3_bucket_name,
            Key=storage_key,
            Body=data,
            ContentType=content_type,
            ServerSideEncryption="AES256",
        )
        return storage_key, safe_name, size_bytes, content_type, data

    def read_bytes(self, storage_key: str) -> bytes:
        try:
            obj = self._s3.get_object(Bucket=self.settings.s3_bucket_name, Key=storage_key)
            return obj["Body"].read()
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found.") from exc

    def delete_object(self, storage_key: str) -> bool:
        self._s3.delete_object(Bucket=self.settings.s3_bucket_name, Key=storage_key)
        return True
