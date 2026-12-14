"""Local filesystem implementation of StoragePort."""

from typing import Tuple

from fastapi import HTTPException, UploadFile, status

from app.adapters.base import StoragePort
from app.adapters.storage.validation import validate_upload
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class LocalFileStorageAdapter(StoragePort):
    """Stores medical records and evidence under LOCAL_STORAGE_DIR for local development."""

    def __init__(self) -> None:
        self.settings = get_settings()

    async def validate_and_store(
        self,
        upload: UploadFile,
        user_id: str,
        folder: str,
    ) -> Tuple[str, str, int, str, bytes]:
        storage_key, safe_name, size_bytes, content_type, data = await validate_upload(
            upload, user_id, folder, self.settings
        )
        dest = self.settings.resolved_local_storage_dir / storage_key
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        logger.info(
            "Stored file in local storage",
            extra={"extra_fields": {"user_id": user_id, "folder": folder, "size_bytes": size_bytes}},
        )
        return storage_key, safe_name, size_bytes, content_type, data

    def read_bytes(self, storage_key: str) -> bytes:
        target = self.settings.resolved_local_storage_dir / storage_key
        if not target.exists():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found.")
        return target.read_bytes()

    def delete_object(self, storage_key: str) -> bool:
        target = self.settings.resolved_local_storage_dir / storage_key
        if target.exists():
            target.unlink()
            return True
        return False
