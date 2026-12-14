"""Supabase Storage implementation of StoragePort."""

from typing import Tuple

from fastapi import HTTPException, UploadFile, status
from supabase import Client, create_client

from app.adapters.base import StoragePort
from app.adapters.storage.validation import validate_upload
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class SupabaseStorageAdapter(StoragePort):
    """Persists medical records and report evidence in a private Supabase Storage bucket."""

    def __init__(self) -> None:
        self.settings = get_settings()
        key = self.settings.supabase_service_role_key or self.settings.supabase_anon_key
        if not self.settings.supabase_url or not key:
            raise RuntimeError(
                "SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set when STORAGE_PROVIDER='supabase'."
            )
        self._client: Client = create_client(self.settings.supabase_url, key)
        self._bucket = self.settings.supabase_storage_bucket

    async def validate_and_store(
        self,
        upload: UploadFile,
        user_id: str,
        folder: str,
    ) -> Tuple[str, str, int, str, bytes]:
        storage_key, safe_name, size_bytes, content_type, data = await validate_upload(
            upload, user_id, folder, self.settings
        )
        self._client.storage.from_(self._bucket).upload(
            path=storage_key,
            file=data,
            file_options={"content-type": content_type, "upsert": "false"},
        )
        logger.info(
            "Stored file in Supabase Storage",
            extra={"extra_fields": {"user_id": user_id, "folder": folder, "size_bytes": size_bytes}},
        )
        return storage_key, safe_name, size_bytes, content_type, data

    def read_bytes(self, storage_key: str) -> bytes:
        try:
            data = self._client.storage.from_(self._bucket).download(storage_key)
            return data
        except Exception as exc:
            logger.warning("Supabase Storage download failed", extra={"extra_fields": {"error": str(exc)}})
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found.") from exc

    def delete_object(self, storage_key: str) -> bool:
        try:
            self._client.storage.from_(self._bucket).remove([storage_key])
            return True
        except Exception:
            return False
