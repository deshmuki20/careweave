"""Shared upload validation and filename sanitization helpers."""

import re
import uuid
from pathlib import Path
from typing import Tuple

from fastapi import HTTPException, UploadFile, status

from app.core.config import Settings

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".png", ".jpg", ".jpeg"}
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "text/plain",
    "image/png",
    "image/jpeg",
    "image/jpg",
    "application/octet-stream",
}


def sanitize_filename(filename: str) -> str:
    base = Path(filename or "document.txt").name
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return safe[:120] or "document.txt"


async def validate_upload(
    upload: UploadFile,
    user_id: str,
    folder: str,
    settings: Settings,
) -> Tuple[str, str, int, str, bytes]:
    safe_name = sanitize_filename(upload.filename or "upload.txt")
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
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if size_bytes > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB.",
        )

    storage_key = f"{user_id}/{folder}/{uuid.uuid4().hex}_{safe_name}"
    return storage_key, safe_name, size_bytes, content_type, data
