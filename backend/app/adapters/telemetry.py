"""Modular telemetry & audit logging adapter (PostgreSQL/Local AuditLogs + structured stdout)."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.adapters.base import TelemetryPort
from app.adapters.database.factory import get_repository
from app.core.config import get_settings
from app.core.logging import get_logger, redact_sensitive_dict

logger = get_logger(__name__)


class CareWeaveTelemetryAdapter(TelemetryPort):
    """Records PHI-redacted audit logs in configured DB and optionally emits AWS CloudWatch metrics."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.audit_repo = get_repository("audit_logs")
        self._cw = None
        if self.settings.effective_telemetry_provider == "aws":
            try:
                import boto3
                self._cw = boto3.client("cloudwatch", region_name=self.settings.aws_region)
            except ImportError:
                logger.warning("boto3 unavailable; CloudWatch metrics disabled")

    def record_audit(
        self,
        user_id: str,
        actor_role: str,
        action: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        safe_details = redact_sensitive_dict(details or {})
        entry = {
            "user_id": user_id,
            "audit_id": f"aud_{uuid.uuid4().hex[:12]}",
            "actor_role": actor_role,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "details": safe_details,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self.audit_repo.put_item(entry)
        logger.info(
            "Audit event recorded",
            extra={
                "extra_fields": {
                    "user_id": user_id,
                    "action": action,
                    "resource_type": resource_type,
                    "resource_id": resource_id,
                }
            },
        )
        self.emit_metric(metric_name=f"Audit_{action}", value=1.0)
        return entry

    def emit_metric(self, metric_name: str, value: float = 1.0, unit: str = "Count") -> None:
        if self._cw is None:
            return
        try:
            self._cw.put_metric_data(
                Namespace=self.settings.cloudwatch_metrics_namespace,
                MetricData=[
                    {
                        "MetricName": metric_name,
                        "Value": value,
                        "Unit": unit,
                        "Timestamp": datetime.now(timezone.utc),
                    }
                ],
            )
        except Exception as exc:
            logger.warning("Failed to emit CloudWatch metric", extra={"extra_fields": {"error": str(exc)}})
