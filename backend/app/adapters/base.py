"""Abstract port interfaces for CareWeave AI infrastructure adapters."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple

from fastapi import UploadFile


class DatabaseRepositoryPort(ABC):
    """Port for structured table persistence (Supabase PostgreSQL, Local JSON, or future AWS DynamoDB)."""

    @abstractmethod
    def put_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Insert or update a record."""

    @abstractmethod
    def get_item(self, pk_val: str, sk_val: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Retrieve a single record by primary key (and optional sort key)."""

    @abstractmethod
    def query_by_pk(self, pk_val: str) -> List[Dict[str, Any]]:
        """Query all records belonging to a partition/owner key."""

    @abstractmethod
    def scan_all(self) -> List[Dict[str, Any]]:
        """Retrieve all records in the table (for directory/admin scans)."""

    @abstractmethod
    def delete_item(self, pk_val: str, sk_val: Optional[str] = None) -> bool:
        """Delete a record by key; returns True if removed."""


class StoragePort(ABC):
    """Port for encrypted binary object storage (Supabase Storage, Local FS, or future AWS S3)."""

    @abstractmethod
    async def validate_and_store(
        self,
        upload: UploadFile,
        user_id: str,
        folder: str,
    ) -> Tuple[str, str, int, str, bytes]:
        """Validate file type/size and persist file. Returns (storage_key, safe_name, size_bytes, content_type, raw_bytes)."""

    @abstractmethod
    def read_bytes(self, storage_key: str) -> bytes:
        """Read stored binary content by storage_key."""

    @abstractmethod
    def delete_object(self, storage_key: str) -> bool:
        """Delete stored binary object by storage_key."""


class AuthProviderPort(ABC):
    """Port for authentication and token verification (Supabase Auth, Local JWT, or future AWS Cognito)."""

    @abstractmethod
    def register_user(
        self,
        full_name: str,
        email: str,
        password: str,
        phone: Optional[str] = None,
    ) -> Tuple[str, Dict[str, Any]]:
        """Register a new patient account. Returns (access_token, user_dict)."""

    @abstractmethod
    def login_user(self, email: str, password: str) -> Tuple[str, Dict[str, Any]]:
        """Authenticate an existing user. Returns (access_token, user_dict)."""

    @abstractmethod
    def verify_token(self, token: str) -> Dict[str, Any]:
        """Validate bearer token and return normalized user claims: user_id, email, role, name."""


class NotificationPort(ABC):
    """Port for notification delivery and persistence."""

    @abstractmethod
    def send_notification(
        self,
        user_id: str,
        title: str,
        message: str,
        domain: str,
        is_emergency: bool = False,
    ) -> Dict[str, Any]:
        """Dispatch and persist a notification."""


class TelemetryPort(ABC):
    """Port for audit logging and operational metrics."""

    @abstractmethod
    def record_audit(
        self,
        user_id: str,
        actor_role: str,
        action: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Persist a PHI-redacted audit entry."""

    @abstractmethod
    def emit_metric(self, metric_name: str, value: float = 1.0, unit: str = "Count") -> None:
        """Emit an operational metric."""
