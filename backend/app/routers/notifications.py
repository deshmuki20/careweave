"""Notifications router."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from app.adapters.dynamodb_adapter import get_repository
from app.core.security import get_current_user
from app.schemas.notifications import NotificationResponse

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=List[NotificationResponse])
def list_notifications(current_user: dict = Depends(get_current_user)):
    items = get_repository("notifications").query_by_pk(current_user["user_id"])
    items.sort(key=lambda n: n.get("created_at", ""), reverse=True)
    return [NotificationResponse(**n) for n in items[:40]]


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
def mark_notification_read(notification_id: str, current_user: dict = Depends(get_current_user)):
    repo = get_repository("notifications")
    item = repo.get_item(current_user["user_id"], notification_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    item["is_read"] = True
    repo.put_item(item)
    return NotificationResponse(**item)
