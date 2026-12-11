"""Centralized environment-based configuration for CareWeave AI."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "CareWeave AI"
    app_env: str = "development"
    debug: bool = True

    # Local / cloud configuration
    use_local_adapters: bool = True
    local_data_dir: str = "./local_data"
    local_storage_dir: str = "./local_storage"

    # Database provider: local / aws / supabase
    database_provider: str = "local"

    # Supabase PostgreSQL
    supabase_database_url: str = ""
    supabase_url: str = ""
    supabase_service_role_key: str = ""

    # Supabase Storage
    storage_provider: str = "local"
    supabase_storage_bucket: str = "careweave-private"

    # Demo data
    seed_demo_data: bool = True

    # Authentication
    jwt_secret_key: str = "dev-only-local-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440

    # CORS
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Groq AI
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    # AWS settings (only if AWS adapters are used)
    aws_region: str = "us-east-1"
    dynamodb_table_prefix: str = "careweave_"
    dynamodb_endpoint_url: str = ""
    s3_bucket_name: str = "careweave-medical-assets-dev"
    max_upload_size_mb: int = 10

    # Cognito
    cognito_user_pool_id: str = ""
    cognito_app_client_id: str = ""
    cognito_region: str = "us-east-1"

    # SNS
    sns_notifications_topic_arn: str = ""
    sns_emergency_topic_arn: str = ""

    # CloudWatch
    cloudwatch_log_group: str = "/aws/lambda/careweave-api"
    cloudwatch_metrics_namespace: str = "CareWeaveAI"

    @property
    def cors_origins_list(self) -> List[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def resolved_local_data_dir(self) -> Path:
        path = Path(self.local_data_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def resolved_local_storage_dir(self) -> Path:
        path = Path(self.local_storage_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
