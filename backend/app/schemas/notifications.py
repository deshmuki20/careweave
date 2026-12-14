"""Notifications and Audit Log schemas."""

from typing import Any, Dict, Optional

from pydantic import BaseModel


class NotificationResponse(BaseModel):
    notification_id: str
    user_id: str
    channel: str
    title: str
    message: str
    domain: str
    is_read: bool = False
    created_at: str


class AuditLogResponse(BaseModel):
    audit_id: str
    user_id: str
    actor_role: str
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    details: Dict[str, Any]
    created_at: str
