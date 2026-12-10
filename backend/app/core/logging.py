"""Structured CloudWatch-compatible logging with PHI redaction."""

import json
import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict

from app.core.config import get_settings

# Keys whose raw values must never appear in application logs
SENSITIVE_LOG_KEYS = {
    "password",
    "password_hash",
    "token",
    "access_token",
    "authorization",
    "allergies",
    "chronic_conditions",
    "medications",
    "medical_history",
    "extracted_text",
    "summary",
    "symptoms",
    "notes",
    "phone",
    "email",
    "address",
}


def redact_sensitive_dict(data: Dict[str, Any]) -> Dict[str, Any]:
    """Return a copy of data with sensitive/PHI fields redacted for safe logging."""
    redacted: Dict[str, Any] = {}
    for key, value in data.items():
        lower_key = key.lower()
        if lower_key in SENSITIVE_LOG_KEYS:
            redacted[key] = "[REDACTED]"
        elif isinstance(value, dict):
            redacted[key] = redact_sensitive_dict(value)
        elif isinstance(value, str):
            # Redact potential email addresses inside freeform strings
            redacted[key] = re.sub(
                r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
                "[REDACTED_EMAIL]",
                value,
            )
        else:
            redacted[key] = value
    return redacted


class CloudWatchJsonFormatter(logging.Formatter):
    """Formats logs as structured JSON suitable for Amazon CloudWatch Logs."""

    def format(self, record: logging.LogRecord) -> str:
        payload: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service": "careweave-api",
        }
        extra = getattr(record, "extra_fields", None)
        if isinstance(extra, dict):
            payload["metadata"] = redact_sensitive_dict(extra)
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def get_logger(name: str) -> logging.Logger:
    """Create or retrieve a configured structured logger."""
    settings = get_settings()
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(CloudWatchJsonFormatter())
        logger.addHandler(handler)
    logger.setLevel(logging.DEBUG if settings.debug else logging.INFO)
    logger.propagate = False
    return logger
