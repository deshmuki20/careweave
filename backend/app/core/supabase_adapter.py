"""Supabase PostgreSQL repository adapter."""

from typing import Any, Dict, List, Optional

import psycopg
from psycopg.types.json import Jsonb

from app.core.config import get_settings


class SupabaseTableRepository:
    """Repository with the same interface as the existing TableRepository."""

    def __init__(self, table_name: str, schema: Dict[str, Optional[str]]):
        self.table_name = table_name
        self.pk_name = schema["pk"]
        self.sk_name = schema["sk"]
        self.settings = get_settings()

        if not self.settings.supabase_database_url:
            raise RuntimeError("SUPABASE_DATABASE_URL is not configured.")

    def _connect(self):
        return psycopg.connect(
            self.settings.supabase_database_url,
            connect_timeout=10,
            sslmode="require",
            prepare_threshold=None,
        )

    def put_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        pk_value = item.get(self.pk_name)

        if pk_value is None:
            raise ValueError(f"Missing primary key: {self.pk_name}")

        sk_value = (
            item.get(self.sk_name) or ""
            if self.sk_name
            else ""
        )

        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO public.careweave_entities
                        (table_name, pk_value, sk_value, data)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (table_name, pk_value, sk_value)
                    DO UPDATE SET
                        data = EXCLUDED.data,
                        updated_at = NOW()
                    """,
                    (
                        self.table_name,
                        str(pk_value),
                        str(sk_value),
                        Jsonb(item),
                    ),
                )

        return item

    def get_item(
        self,
        pk_val: str,
        sk_val: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:

        with self._connect() as conn:
            with conn.cursor() as cursor:

                if self.sk_name and sk_val is not None:
                    cursor.execute(
                        """
                        SELECT data
                        FROM public.careweave_entities
                        WHERE table_name = %s
                          AND pk_value = %s
                          AND sk_value = %s
                        LIMIT 1
                        """,
                        (self.table_name, str(pk_val), str(sk_val)),
                    )
                else:
                    cursor.execute(
                        """
                        SELECT data
                        FROM public.careweave_entities
                        WHERE table_name = %s
                          AND pk_value = %s
                        ORDER BY sk_value
                        LIMIT 1
                        """,
                        (self.table_name, str(pk_val)),
                    )

                row = cursor.fetchone()

        return row[0] if row else None

    def query_by_pk(self, pk_val: str) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT data
                    FROM public.careweave_entities
                    WHERE table_name = %s
                      AND pk_value = %s
                    ORDER BY sk_value
                    """,
                    (self.table_name, str(pk_val)),
                )
                rows = cursor.fetchall()

        return [row[0] for row in rows]

    def scan_all(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT data
                    FROM public.careweave_entities
                    WHERE table_name = %s
                    ORDER BY pk_value, sk_value
                    """,
                    (self.table_name,),
                )
                rows = cursor.fetchall()

        return [row[0] for row in rows]

    def delete_item(
        self,
        pk_val: str,
        sk_val: Optional[str] = None,
    ) -> bool:

        with self._connect() as conn:
            with conn.cursor() as cursor:

                if self.sk_name and sk_val is not None:
                    cursor.execute(
                        """
                        DELETE FROM public.careweave_entities
                        WHERE table_name = %s
                          AND pk_value = %s
                          AND sk_value = %s
                        """,
                        (self.table_name, str(pk_val), str(sk_val)),
                    )
                else:
                    cursor.execute(
                        """
                        DELETE FROM public.careweave_entities
                        WHERE table_name = %s
                          AND pk_value = %s
                        """,
                        (self.table_name, str(pk_val)),
                    )

                deleted = cursor.rowcount > 0

        return deleted
