"""DynamoDB repository adapter with seamless local JSON persistence fallback."""

import json
import threading
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional

import boto3
from boto3.dynamodb.conditions import Key

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Logical table keys and their DynamoDB PK/SK definitions
TABLE_SCHEMAS: Dict[str, Dict[str, Optional[str]]] = {
    "users": {"pk": "user_id", "sk": None},
    "health_profiles": {"pk": "user_id", "sk": None},
    "medical_records": {"pk": "user_id", "sk": "record_id"},
    "reminders": {"pk": "user_id", "sk": "reminder_id"},
    "doctors": {"pk": "doctor_id", "sk": None},
    "appointments": {"pk": "user_id", "sk": "appointment_id"},
    "emergency_requests": {"pk": "user_id", "sk": "request_id"},
    "emergency_contacts": {"pk": "user_id", "sk": "contact_id"},
    "healthcare_reports": {"pk": "report_id", "sk": None},
    "notifications": {"pk": "user_id", "sk": "notification_id"},
    "conversation_history": {"pk": "user_id", "sk": "message_id"},
    "audit_logs": {"pk": "user_id", "sk": "audit_id"},
}


def _to_dynamodb_safe(obj: Any) -> Any:
    """Convert floats to Decimal recursively for boto3 DynamoDB compatibility."""
    if isinstance(obj, float):
        return Decimal(str(obj))
    if isinstance(obj, dict):
        return {k: _to_dynamodb_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_dynamodb_safe(v) for v in obj]
    return obj


def _from_dynamodb_safe(obj: Any) -> Any:
    """Convert Decimal values back to float/int for JSON serialization."""
    if isinstance(obj, Decimal):
        return int(obj) if obj % 1 == 0 else float(obj)
    if isinstance(obj, dict):
        return {k: _from_dynamodb_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_from_dynamodb_safe(v) for v in obj]
    return obj


class TableRepository:
    """Unified repository supporting both Amazon DynamoDB and local JSON files."""

    _locks: Dict[str, threading.Lock] = {}
    _global_lock = threading.Lock()

    def __init__(self, table_name: str):
        if table_name not in TABLE_SCHEMAS:
            raise ValueError(f"Unknown table name: {table_name}")
        self.table_name = table_name
        self.schema = TABLE_SCHEMAS[table_name]
        self.pk_name = self.schema["pk"] or "id"
        self.sk_name = self.schema["sk"]
        self.settings = get_settings()

        with self._global_lock:
            if table_name not in self._locks:
                self._locks[table_name] = threading.Lock()
        self._lock = self._locks[table_name]

        self._ddb_table = None
        if not self.settings.use_local_adapters:
            kwargs: Dict[str, Any] = {"region_name": self.settings.aws_region}
            if self.settings.dynamodb_endpoint_url:
                kwargs["endpoint_url"] = self.settings.dynamodb_endpoint_url
            resource = boto3.resource("dynamodb", **kwargs)
            full_name = f"{self.settings.dynamodb_table_prefix}{table_name}"
            self._ddb_table = resource.Table(full_name)

    @property
    def _local_file(self) -> Path:
        return self.settings.resolved_local_data_dir / f"{self.table_name}.json"

    def _read_local(self) -> List[Dict[str, Any]]:
        if not self._local_file.exists():
            return []
        try:
            raw = self._local_file.read_text(encoding="utf-8")
            data = json.loads(raw) if raw.strip() else []
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError) as exc:
            logger.error("Failed reading local table", extra={"extra_fields": {"table": self.table_name, "error": str(exc)}})
            return []

    def _write_local(self, items: List[Dict[str, Any]]) -> None:
        self._local_file.write_text(json.dumps(items, indent=2, default=str), encoding="utf-8")

    def _matches_key(self, item: Dict[str, Any], pk_val: str, sk_val: Optional[str] = None) -> bool:
        if item.get(self.pk_name) != pk_val:
            return False
        if self.sk_name and sk_val is not None:
            return item.get(self.sk_name) == sk_val
        return True

    def put_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        if self._ddb_table is not None:
            self._ddb_table.put_item(Item=_to_dynamodb_safe(item))
            return item

        with self._lock:
            items = self._read_local()
            pk_val = item[self.pk_name]
            sk_val = item.get(self.sk_name) if self.sk_name else None
            updated = [x for x in items if not self._matches_key(x, pk_val, sk_val)]
            updated.append(item)
            self._write_local(updated)
            return item

    def get_item(self, pk_val: str, sk_val: Optional[str] = None) -> Optional[Dict[str, Any]]:
        if self._ddb_table is not None:
            key: Dict[str, Any] = {self.pk_name: pk_val}
            if self.sk_name and sk_val is not None:
                key[self.sk_name] = sk_val
            resp = self._ddb_table.get_item(Key=key)
            raw = resp.get("Item")
            return _from_dynamodb_safe(raw) if raw else None

        with self._lock:
            for item in self._read_local():
                if self._matches_key(item, pk_val, sk_val):
                    return item
            return None

    def query_by_pk(self, pk_val: str) -> List[Dict[str, Any]]:
        if self._ddb_table is not None:
            resp = self._ddb_table.query(KeyConditionExpression=Key(self.pk_name).eq(pk_val))
            return [_from_dynamodb_safe(x) for x in resp.get("Items", [])]

        with self._lock:
            return [x for x in self._read_local() if x.get(self.pk_name) == pk_val]

    def scan_all(self) -> List[Dict[str, Any]]:
        if self._ddb_table is not None:
            resp = self._ddb_table.scan()
            items = resp.get("Items", [])
            while "LastEvaluatedKey" in resp:
                resp = self._ddb_table.scan(ExclusiveStartKey=resp["LastEvaluatedKey"])
                items.extend(resp.get("Items", []))
            return [_from_dynamodb_safe(x) for x in items]

        with self._lock:
            return self._read_local()

    def delete_item(self, pk_val: str, sk_val: Optional[str] = None) -> bool:
        if self._ddb_table is not None:
            key: Dict[str, Any] = {self.pk_name: pk_val}
            if self.sk_name and sk_val is not None:
                key[self.sk_name] = sk_val
            self._ddb_table.delete_item(Key=key)
            return True

        with self._lock:
            items = self._read_local()
            new_items = [x for x in items if not self._matches_key(x, pk_val, sk_val)]
            deleted = len(new_items) != len(items)
            if deleted:
                self._write_local(new_items)
            return deleted


def get_repository(table_name: str):
    """Return the configured database repository."""

    if table_name not in TABLE_SCHEMAS:
        raise ValueError(f"Unknown table name: {table_name}")

    settings = get_settings()

    if settings.database_provider.lower() == "supabase":
        from app.adapters.supabase_adapter import SupabaseTableRepository

        return SupabaseTableRepository(
            table_name,
            TABLE_SCHEMAS[table_name],
        )

    return TableRepository(table_name)
