"""Supabase PostgreSQL repository adapter using psycopg v3."""

from datetime import datetime
from typing import Any, Dict, List, Optional

import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.adapters.base import DatabaseRepositoryPort
from app.adapters.database.schemas import JSONB_COLUMNS, TABLE_SCHEMAS
from app.core.config import get_settings


def _normalize_row(row: Dict[str, Any]) -> Dict[str, Any]:
    """Convert PostgreSQL datetime values to ISO-8601 strings expected by Pydantic schemas."""
    out: Dict[str, Any] = {}
    for key, val in row.items():
        if isinstance(val, datetime):
            out[key] = val.isoformat()
        else:
            out[key] = val
    return out


def _adapt_param(col: str, val: Any) -> Any:
    if col in JSONB_COLUMNS or isinstance(val, (dict, list)):
        return Jsonb(val)
    return val


class SupabasePostgresRepository(DatabaseRepositoryPort):
    """PostgreSQL implementation of DatabaseRepositoryPort targeting Supabase Postgres."""

    def __init__(self, table_name: str) -> None:
        if table_name not in TABLE_SCHEMAS:
            raise ValueError(f"Unknown table name: {table_name}")
        self.table_name = table_name
        self.schema = TABLE_SCHEMAS[table_name]
        self.pk_name = self.schema["pk"] or "id"
        self.sk_name = self.schema["sk"]
        self.settings = get_settings()

        if not self.settings.supabase_db_url:
            raise RuntimeError(
                "SUPABASE_DB_URL must be configured when DB_PROVIDER/INFRA_PROVIDER is set to 'supabase'."
            )

    def _connect(self) -> psycopg.Connection:
        return psycopg.connect(self.settings.supabase_db_url, row_factory=dict_row)

    def put_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        cols = list(item.keys())
        conflict_cols = [self.pk_name] + ([self.sk_name] if self.sk_name else [])
        update_cols = [c for c in cols if c not in conflict_cols]

        col_idents = sql.SQL(", ").join(sql.Identifier(c) for c in cols)
        placeholders = sql.SQL(", ").join(sql.Placeholder() for _ in cols)
        conflict_target = sql.SQL(", ").join(sql.Identifier(c) for c in conflict_cols)

        if update_cols:
            set_clause = sql.SQL(", ").join(
                sql.SQL("{} = EXCLUDED.{}").format(sql.Identifier(c), sql.Identifier(c))
                for c in update_cols
            )
            query = sql.SQL(
                "INSERT INTO {} ({}) VALUES ({}) ON CONFLICT ({}) DO UPDATE SET {}"
            ).format(
                sql.Identifier(self.table_name),
                col_idents,
                placeholders,
                conflict_target,
                set_clause,
            )
        else:
            query = sql.SQL(
                "INSERT INTO {} ({}) VALUES ({}) ON CONFLICT ({}) DO NOTHING"
            ).format(
                sql.Identifier(self.table_name),
                col_idents,
                placeholders,
                conflict_target,
            )

        values = [_adapt_param(c, item[c]) for c in cols]
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(query, values)
            conn.commit()
        return item

    def get_item(self, pk_val: str, sk_val: Optional[str] = None) -> Optional[Dict[str, Any]]:
        if self.sk_name and sk_val is not None:
            query = sql.SQL("SELECT * FROM {} WHERE {} = %s AND {} = %s LIMIT 1").format(
                sql.Identifier(self.table_name),
                sql.Identifier(self.pk_name),
                sql.Identifier(self.sk_name),
            )
            params: tuple = (pk_val, sk_val)
        else:
            query = sql.SQL("SELECT * FROM {} WHERE {} = %s LIMIT 1").format(
                sql.Identifier(self.table_name),
                sql.Identifier(self.pk_name),
            )
            params = (pk_val,)

        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                row = cur.fetchone()
                return _normalize_row(row) if row else None

    def query_by_pk(self, pk_val: str) -> List[Dict[str, Any]]:
        query = sql.SQL("SELECT * FROM {} WHERE {} = %s").format(
            sql.Identifier(self.table_name),
            sql.Identifier(self.pk_name),
        )
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (pk_val,))
                return [_normalize_row(r) for r in cur.fetchall()]

    def scan_all(self) -> List[Dict[str, Any]]:
        query = sql.SQL("SELECT * FROM {}").format(sql.Identifier(self.table_name))
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(query)
                return [_normalize_row(r) for r in cur.fetchall()]

    def delete_item(self, pk_val: str, sk_val: Optional[str] = None) -> bool:
        if self.sk_name and sk_val is not None:
            query = sql.SQL("DELETE FROM {} WHERE {} = %s AND {} = %s").format(
                sql.Identifier(self.table_name),
                sql.Identifier(self.pk_name),
                sql.Identifier(self.sk_name),
            )
            params: tuple = (pk_val, sk_val)
        else:
            query = sql.SQL("DELETE FROM {} WHERE {} = %s").format(
                sql.Identifier(self.table_name),
                sql.Identifier(self.pk_name),
            )
            params = (pk_val,)

        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                deleted = cur.rowcount > 0
            conn.commit()
            return deleted
