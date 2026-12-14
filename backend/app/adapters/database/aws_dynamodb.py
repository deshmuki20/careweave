"""Optional AWS DynamoDB repository adapter (deferred extension when AWS account is available)."""

from decimal import Decimal
from typing import Any, Dict, List, Optional

from app.adapters.base import DatabaseRepositoryPort
from app.adapters.database.schemas import TABLE_SCHEMAS
from app.core.config import get_settings


def _to_dynamodb_safe(obj: Any) -> Any:
    if isinstance(obj, float):
        return Decimal(str(obj))
    if isinstance(obj, dict):
        return {k: _to_dynamodb_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_dynamodb_safe(v) for v in obj]
    return obj


def _from_dynamodb_safe(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return int(obj) if obj % 1 == 0 else float(obj)
    if isinstance(obj, dict):
        return {k: _from_dynamodb_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_from_dynamodb_safe(v) for v in obj]
    return obj


class DynamoDBTableRepository(DatabaseRepositoryPort):
    """DynamoDB implementation kept for future AWS re-integration."""

    def __init__(self, table_name: str) -> None:
        if table_name not in TABLE_SCHEMAS:
            raise ValueError(f"Unknown table name: {table_name}")
        try:
            import boto3
            from boto3.dynamodb.conditions import Key
        except ImportError as exc:
            raise RuntimeError("boto3 is required when DB_PROVIDER='aws'.") from exc

        self._Key = Key
        self.table_name = table_name
        self.schema = TABLE_SCHEMAS[table_name]
        self.pk_name = self.schema["pk"] or "id"
        self.sk_name = self.schema["sk"]
        self.settings = get_settings()

        kwargs: Dict[str, Any] = {"region_name": self.settings.aws_region}
        if self.settings.dynamodb_endpoint_url:
            kwargs["endpoint_url"] = self.settings.dynamodb_endpoint_url
        resource = boto3.resource("dynamodb", **kwargs)
        self._table = resource.Table(f"{self.settings.dynamodb_table_prefix}{table_name}")

    def put_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        self._table.put_item(Item=_to_dynamodb_safe(item))
        return item

    def get_item(self, pk_val: str, sk_val: Optional[str] = None) -> Optional[Dict[str, Any]]:
        key: Dict[str, Any] = {self.pk_name: pk_val}
        if self.sk_name and sk_val is not None:
            key[self.sk_name] = sk_val
        resp = self._table.get_item(Key=key)
        raw = resp.get("Item")
        return _from_dynamodb_safe(raw) if raw else None

    def query_by_pk(self, pk_val: str) -> List[Dict[str, Any]]:
        resp = self._table.query(KeyConditionExpression=self._Key(self.pk_name).eq(pk_val))
        return [_from_dynamodb_safe(x) for x in resp.get("Items", [])]

    def scan_all(self) -> List[Dict[str, Any]]:
        resp = self._table.scan()
        items = resp.get("Items", [])
        while "LastEvaluatedKey" in resp:
            resp = self._table.scan(ExclusiveStartKey=resp["LastEvaluatedKey"])
            items.extend(resp.get("Items", []))
        return [_from_dynamodb_safe(x) for x in items]

    def delete_item(self, pk_val: str, sk_val: Optional[str] = None) -> bool:
        key: Dict[str, Any] = {self.pk_name: pk_val}
        if self.sk_name and sk_val is not None:
            key[self.sk_name] = sk_val
        self._table.delete_item(Key=key)
        return True
