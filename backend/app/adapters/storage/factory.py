"""Storage adapter factory selecting provider from configuration."""

from app.adapters.base import StoragePort
from app.adapters.storage.aws_s3 import S3StorageAdapter
from app.adapters.storage.local_fs import LocalFileStorageAdapter
from app.adapters.storage.supabase_storage import SupabaseStorageAdapter
from app.core.config import get_settings


def get_storage_adapter() -> StoragePort:
    provider = get_settings().effective_storage_provider
    if provider == "supabase":
        return SupabaseStorageAdapter()
    if provider == "aws":
        return S3StorageAdapter()
    return LocalFileStorageAdapter()
