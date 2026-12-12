"""Supabase PostgreSQL repository adapter."""

def put_item(self, item: dict) -> dict:
        pk_value = str(item[self.pk_name])
        sk_value = str(item.get(self.sk_name) or "") if self.sk_name else ""

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO public.careweave_entities
                    (table_name, pk_value, sk_value, data, created_at, updated_at)
                VALUES (%s, %s, %s, %s::jsonb, NOW(), NOW())
                ON CONFLICT (table_name, pk_value, sk_value)
                DO UPDATE SET
                    data = EXCLUDED.data,
                    updated_at = NOW()
                """,
                (
                    self.table_name,
                    pk_value,
                    sk_value,
                    json.dumps(item, default=str),
                ),
            )
        return item
class SupabaseTableRepository:

    def __init__(self, table_name: str, schema: dict):
        self.table_name = table_name
        self.pk_name = schema["pk"]
        self.sk_name = schema["sk"]
        self.settings = get_settings()

        if not self.settings.supabase_database_url:
            raise RuntimeError("SUPABASE_DATABASE_URL is missing.")

    def _connect(self):
        return psycopg.connect(
            self.settings.supabase_database_url,
            sslmode="require",
            prepare_threshold=None,
            row_factory=dict_row,
        )

    def put_item(self, item: dict) -> dict:
        pk_value = str(item[self.pk_name])
        sk_value = str(item.get(self.sk_name) or "") if self.sk_name else ""

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO public.careweave_entities
                    (table_name, pk_value, sk_value, data, updated_at)
                VALUES (%s, %s, %s, %s::jsonb, NOW())
                ON CONFLICT (table_name, pk_value, sk_value)
                DO UPDATE SET
                    data = EXCLUDED.data,
                    updated_at = NOW()
                """,
                (
                    self.table_name,
                    pk_value,
                    sk_value,
                    json.dumps(item, default=str),
                ),
            )
        return item

    def get_item(self, pk_val: str, sk_val=None):
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT data FROM public.careweave_entities
                WHERE table_name = %s
                  AND pk_value = %s
                  AND sk_value = %s
                """,
                (
                    self.table_name,
                    str(pk_val),
                    str(sk_val or "") if self.sk_name else "",
                ),
            ).fetchone()

        return row["data"] if row else None

    def query_by_pk(self, pk_val: str) -> list:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT data FROM public.careweave_entities
                WHERE table_name = %s AND pk_value = %s
                """,
                (self.table_name, str(pk_val)),
            ).fetchall()

        return [row["data"] for row in rows]

    def scan_all(self) -> list:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT data FROM public.careweave_entities
                WHERE table_name = %s
                """,
                (self.table_name,),
            ).fetchall()

        return [row["data"] for row in rows]

    def delete_item(self, pk_val: str, sk_val=None) -> bool:
        with self._connect() as conn:
            cursor = conn.execute(
                """
                DELETE FROM public.careweave_entities
                WHERE table_name = %s
                  AND pk_value = %s
                  AND sk_value = %s
                """,
                (
                    self.table_name,
                    str(pk_val),
                    str(sk_val or "") if self.sk_name else "",
                ),
            )

        return cursor.rowcount > 0
