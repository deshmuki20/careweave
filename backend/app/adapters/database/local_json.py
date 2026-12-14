"""Local JSON file repository implementing DatabaseRepositoryPort for zero-credential dev/tests."""

import json
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.adapters.base import DatabaseRepositoryPort
from app.adapters.database.schemas import TABLE_SCHEMAS
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class LocalJsonTableRepository(DatabaseRepositoryPort):
    """Thread-safe local JSON repository mirroring table PK/SK semantics."""

    _locks: Dict[str, threading.Lock] = {}
    _global_lock = threading.Lock()

    def __init__(self, table_name: str) -> None:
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
        with self._lock:
            items = self._read_local()
            pk_val = item[self.pk_name]
            sk_val = item.get(self.sk_name) if self.sk_name else None
            updated = [x for x in items if not self._matches_key(x, pk_val, sk_val)]
            updated.append(item)
            self._write_local(updated)
            return item

    def get_item(self, pk_val: str, sk_val: Optional[str] = None) -> Optional[Dict[str, Any]]:
        with self._lock:
            for item in self._read_local():
                if self._matches_key(item, pk_val, sk_val):
                    return item
            return None

    def query_by_pk(self, pk_val: str) -> List[Dict[str, Any]]:
        with self._lock:
            return [x for x in self._read_local() if x.get(self.pk_name) == pk_val]

    def scan_all(self) -> List[Dict[str, Any]]:
        with self._lock:
            return self._read_local()

    def delete_item(self, pk_val: str, sk_val: Optional[str] = None) -> bool:
        with self._lock:
            items = self._read_local()
            new_items = [x for x in items if not self._matches_key(x, pk_val, sk_val)]
            deleted = len(new_items) != len(items)
            if deleted:
                self._write_local(new_items)
            return deleted
