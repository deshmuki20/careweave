"""Modular notification service persisting to database with optional external push extension."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.adapters.base import NotificationPort
from app.adapters.database.factory import get_repository
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class CareWeaveNotificationAdapter(NotificationPort):
    """Stores notifications in Supabase PostgreSQL / Local JSON; optional AWS SNS extension."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.repo = get_repository("notifications")
        self._sns = None
        if self.settings.effective_notification_provider == "aws" and (
            self.settings.sns_notifications_topic_arn or self.settings.sns_emergency_topic_arn
        ):
            try:
                import boto3
                self._sns = boto3.client("sns", region_name=self.settings.aws_region)
            except ImportError:
                logger.warning("boto3 unavailable; SNS external push skipped")

    def send_notification(
        self,
        user_id: str,
        title: str,
        message: str,
        domain: str,
        is_emergency: bool = False,
    ) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        channel = (
            "supabase_postgres_feed"
            if self.settings.effective_db_provider == "supabase"
            else "local_in_app"
        )

        if self._sns is not None:
            topic_arn: Optional[str] = (
                self.settings.sns_emergency_topic_arn
                if is_emergency
                else self.settings.sns_notifications_topic_arn
            )
            if topic_arn:
                try:
                    self._sns.publish(TopicArn=topic_arn, Subject=title[:100], Message=message)
                    channel = "amazon_sns"
                except Exception as exc:
                    logger.error(
                        "SNS publish failed; persisting in-app notification",
                        extra={"extra_fields": {"error": str(exc), "domain": domain}},
                    )

        item = {
            "user_id": user_id,
            "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
            "channel": channel,
            "title": title,
            "message": message,
            "domain": domain,
            "is_read": False,
            "created_at": now,
        }
        self.repo.put_item(item)
        return item
