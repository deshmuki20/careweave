"""Secure file storage using Supabase Storage, AWS S3, or local storage."""

import re
import uuid
from pathlib import Path
from typing import Tuple
from urllib.parse import quote

import boto3
import httpx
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
    """Handles private medical document storage."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.storage_provider = self.settings.storage_provider.lower()
        self._s3_client = None

        if self.storage_provider == "aws":
            self._s3_client = boto3.client(
                "s3",
                region_name=self.settings.aws_region,
            )

    def _sanitize_filename(self, filename: str) -> str:
        base = Path(filename or "document.txt").name
        safe = re.sub(r"[^A-Za-z0-9._-]", "_", base)
        return safe[:120] or "document.txt"

    def _supabase_headers(self) -> dict:
        if not self.settings.supabase_url:
            raise RuntimeError("SUPABASE_URL is not configured.")

        if not self.settings.supabase_service_role_key:
            raise RuntimeError("SUPABASE_SERVICE_ROLE_KEY is not configured.")

        return {
            "apikey": self.settings.supabase_service_role_key,
            "Authorization": (
                f"Bearer {self.settings.supabase_service_role_key}"
            ),
        }

    def _supabase_object_url(self, storage_key: str, download: bool = False) -> str:
        base_url = self.settings.supabase_url.rstrip("/")
        bucket = quote(self.settings.supabase_storage_bucket, safe="")
        key = quote(storage_key, safe="/")

        if download:
            endpoint = "authenticated"
        else:
            endpoint = ""

        if endpoint:
            return (
                f"{base_url}/storage/v1/object/"
                f"{endpoint}/{bucket}/{key}"
            )

        return f"{base_url}/storage/v1/object/{bucket}/{key}"

    async def validate_and_store(
        self,
        upload: UploadFile,
        user_id: str,
        folder: str,
    ) -> Tuple[str, str, int, str, bytes]:

        safe_name = self._sanitize_filename(
            upload.filename or "upload.txt"
        )

        ext = Path(safe_name).suffix.lower()
        content_type = (
            upload.content_type or "application/octet-stream"
        ).lower()

        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported file extension.",
            )

        if content_type not in ALLOWED_CONTENT_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported content type.",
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
                detail="Uploaded file exceeds the maximum allowed size.",
            )

        storage_key = (
            f"{user_id}/{folder}/"
            f"{uuid.uuid4().hex}_{safe_name}"
        )

        if self.storage_provider == "supabase":
            headers = self._supabase_headers()
            headers["Content-Type"] = content_type
            headers["x-upsert"] = "true"

            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.post(
                        self._supabase_object_url(storage_key),
                        content=data,
                        headers=headers,
                    )
                    response.raise_for_status()

            except httpx.HTTPError as exc:
                logger.error(
                    "Supabase Storage upload failed",
                    extra={
                        "extra_fields": {
                            "user_id": user_id,
                            "error": str(exc),
                        }
                    },
                )
                raise HTTPException(
                    status_code=502,
                    detail="Unable to store uploaded document.",
                ) from exc

        elif self.storage_provider == "aws":
            self._s3_client.put_object(
                Bucket=self.settings.s3_bucket_name,
                Key=storage_key,
                Body=data,
                ContentType=content_type,
                ServerSideEncryption="AES256",
            )

        else:
            destination = (
                self.settings.resolved_local_storage_dir / storage_key
            )
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)

        logger.info(
            "Stored uploaded file",
            extra={
                "extra_fields": {
                    "user_id": user_id,
                    "folder": folder,
                    "size_bytes": size_bytes,
                }
            },
        )

        return storage_key, safe_name, size_bytes, content_type, data

    def read_bytes(self, storage_key: str) -> bytes:

        if self.storage_provider == "supabase":
            headers = self._supabase_headers()

            try:
                with httpx.Client(timeout=30.0) as client:
                    response = client.get(
                        self._supabase_object_url(
                            storage_key,
                            download=True,
                        ),
                        headers=headers,
                    )

                if response.status_code == 404:
                    raise HTTPException(
                        status_code=404,
                        detail="Stored file not found.",
                    )

                response.raise_for_status()
                return response.content

            except HTTPException:
                raise

            except httpx.HTTPError as exc:
                logger.error(
                    "Supabase Storage download failed",
                    extra={"extra_fields": {"error": str(exc)}},
                )
                raise HTTPException(
                    status_code=502,
                    detail="Unable to retrieve stored document.",
                ) from exc

        if self.storage_provider == "aws":
            obj = self._s3_client.get_object(
                Bucket=self.settings.s3_bucket_name,
                Key=storage_key,
            )
            return obj["Body"].read()

        target = (
            self.settings.resolved_local_storage_dir / storage_key
        )

        if not target.exists():
            raise HTTPException(
                status_code=404,
                detail="Stored file not found.",
            )

        return target.read_bytes()
