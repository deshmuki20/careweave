"""Amazon S3 file storage adapter with local filesystem fallback and validation."""

import re
import uuid
from pathlib import Path
from typing import Tuple

import boto3
from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".png", ".jpg", ".jpeg"}
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "text/plain",
    "image/png",
    "image/jpeg",
    "image/jpg",
    "application/octet-stream",
}


class StorageAdapter:
    """Handles secure medical record & report evidence uploads in S3 or local storage."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._s3_client = None
        if not self.settings.use_local_adapters:
            self._s3_client = boto3.client("s3", region_name=self.settings.aws_region)

    def _sanitize_filename(self, filename: str) -> str:
        base = Path(filename or "document.txt").name
        safe = re.sub(r"[^A-Za-z0-9._-]", "_", base)
        return safe[:120] or "document.txt"

    async def validate_and_store(
        self,
        upload: UploadFile,
        user_id: str,
        folder: str,
    ) -> Tuple[str, str, int, str, bytes]:
        """Validate file type/size and persist to S3 or local disk."""
        safe_name = self._sanitize_filename(upload.filename or "upload.txt")
        ext = Path(safe_name).suffix.lower()
        content_type = (upload.content_type or "application/octet-stream").lower()

        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file extension '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
            )
        if content_type not in ALLOWED_CONTENT_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported content type '{content_type}'.",
            )

        data = await upload.read()
        size_bytes = len(data)
        if size_bytes == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty.",
            )
        if size_bytes > self.settings.max_upload_size_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File exceeds maximum allowed size of {self.settings.max_upload_size_mb} MB.",
            )

        storage_key = f"{user_id}/{folder}/{uuid.uuid4().hex}_{safe_name}"

        if self._s3_client is not None:
            self._s3_client.put_object(
                Bucket=self.settings.s3_bucket_name,
                Key=storage_key,
                Body=data,
                ContentType=content_type,
                ServerSideEncryption="AES256",
            )
        else:
            dest = self.settings.resolved_local_storage_dir / storage_key
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)

        logger.info(
            "Stored uploaded file securely",
            extra={"extra_fields": {"user_id": user_id, "folder": folder, "size_bytes": size_bytes}},
        )
        return storage_key, safe_name, size_bytes, content_type, data

    def read_bytes(self, storage_key: str) -> bytes:
        """Retrieve file contents from S3 or local storage."""
        if self._s3_client is not None:
            obj = self._s3_client.get_object(Bucket=self.settings.s3_bucket_name, Key=storage_key)
            return obj["Body"].read()

        target = self.settings.resolved_local_storage_dir / storage_key
        if not target.exists():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found.")
        return target.read_bytes()
