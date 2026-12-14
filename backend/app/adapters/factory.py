"""Central factory facade for all CareWeave AI infrastructure adapters."""

from app.adapters.auth.factory import get_auth_adapter
from app.adapters.base import NotificationPort, TelemetryPort
from app.adapters.database.factory import get_repository
from app.adapters.notifications import CareWeaveNotificationAdapter
from app.adapters.storage.factory import get_storage_adapter
from app.adapters.telemetry import CareWeaveTelemetryAdapter


def get_notification_service() -> NotificationPort:
    return CareWeaveNotificationAdapter()


def get_telemetry_service() -> TelemetryPort:
    return CareWeaveTelemetryAdapter()


__all__ = [
    "get_auth_adapter",
    "get_notification_service",
    "get_repository",
    "get_storage_adapter",
    "get_telemetry_service",
]
