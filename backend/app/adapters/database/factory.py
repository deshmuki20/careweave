"""Database repository factory selecting provider from configuration."""

from app.adapters.base import DatabaseRepositoryPort
from app.adapters.database.aws_dynamodb import DynamoDBTableRepository
from app.adapters.database.local_json import LocalJsonTableRepository
from app.adapters.database.supabase_postgres import SupabasePostgresRepository
from app.core.config import get_settings


def get_repository(table_name: str) -> DatabaseRepositoryPort:
    provider = get_settings().effective_db_provider
    if provider == "supabase":
        return SupabasePostgresRepository(table_name)
    if provider == "aws":
        return DynamoDBTableRepository(table_name)
    return LocalJsonTableRepository(table_name)
