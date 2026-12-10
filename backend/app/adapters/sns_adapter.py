"""Amazon SNS notification adapter with local DynamoDB/JSON notification feed."""

import uuid
from datetime import datetime, timezone
from typing import Optional

import boto3

from app.adapters.dynamodb_adapter import get_repository
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class NotificationAdapter:
    """Dispatches user/emergency alerts via Amazon SNS and records them in Notifications table."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.repo = get_repository("notifications")
        self._sns = None
        if not self.settings.use_local_adapters and (
            self.settings.sns_notifications_topic_arn or self.settings.sns_emergency_topic_arn
        ):
            self._sns = boto3.client("sns", region_name=self.settings.aws_region)

    def send_notification(
        self,
        user_id: str,
        title: str,
        message: str,
        domain: str,
        is_emergency: bool = False,
    ) -> dict:
        now = datetime.now(timezone.utc).isoformat()
        channel = "local_in_app"

        if self._sns is not None:
            topic_arn: Optional[str] = (
                self.settings.sns_emergency_topic_arn if is_emergency else self.settings.sns_notifications_topic_arn
            )
            if topic_arn:
                try:
                    self._sns.publish(
                        TopicArn=topic_arn,
                        Subject=title[:100],
                        Message=message,
                    )
                    channel = "amazon_sns"
                except Exception as exc:
                    logger.error(
                        "SNS publish failed; falling back to in-app record",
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
