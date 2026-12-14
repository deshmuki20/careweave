"""Centralized environment-based configuration for CareWeave AI."""

from functools import lru_cache
from pathlib import Path
from typing import List, Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ProviderMode = Literal["local", "supabase", "aws"]


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "CareWeave AI"
    app_env: str = "development"
    debug: bool = True

    # Modular Infrastructure Provider Selection ("local" | "supabase" | "aws")
    # Setting INFRA_PROVIDER applies to all services unless overridden per service.
    infra_provider: ProviderMode = "local"
    db_provider: ProviderMode | None = None
    storage_provider: ProviderMode | None = None
    auth_provider: ProviderMode | None = None
    notification_provider: ProviderMode | None = None
    telemetry_provider: ProviderMode | None = None

    # Local Development Directories
    local_data_dir: str = "./local_data"
    local_storage_dir: str = "./local_storage"

    # Local Auth / JWT Fallback
    jwt_secret_key: str = "dev-only-local-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440

    # CORS
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # AI Orchestration (Groq API)
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    # --- Supabase Configuration ---
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""
    supabase_db_url: str = ""
    supabase_storage_bucket: str = "careweave-medical-assets"
    max_upload_size_mb: int = 10

    # --- Optional Deferred AWS Extension Settings ---
    aws_region: str = "us-east-1"
    dynamodb_table_prefix: str = "careweave_"
    dynamodb_endpoint_url: str = ""
    s3_bucket_name: str = ""
    cognito_user_pool_id: str = ""
    cognito_app_client_id: str = ""
    cognito_region: str = "us-east-1"
    sns_notifications_topic_arn: str = ""
    sns_emergency_topic_arn: str = ""
    cloudwatch_log_group: str = "/aws/lambda/careweave-api"
    cloudwatch_metrics_namespace: str = "CareWeaveAI"

    @property
    def effective_db_provider(self) -> ProviderMode:
        return self.db_provider or self.infra_provider

    @property
    def effective_storage_provider(self) -> ProviderMode:
        return self.storage_provider or self.infra_provider

    @property
    def effective_auth_provider(self) -> ProviderMode:
        return self.auth_provider or self.infra_provider

    @property
    def effective_notification_provider(self) -> ProviderMode:
        return self.notification_provider or self.infra_provider

    @property
    def effective_telemetry_provider(self) -> ProviderMode:
        return self.telemetry_provider or self.infra_provider

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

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
    """Return cached settings instance."""
    return Settings()
