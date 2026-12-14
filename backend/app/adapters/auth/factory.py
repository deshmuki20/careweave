"""Authentication adapter factory selecting provider from configuration."""

from app.adapters.auth.aws_cognito import CognitoAuthAdapter
from app.adapters.auth.local_auth import LocalJwtAuthAdapter
from app.adapters.auth.supabase_auth import SupabaseAuthAdapter
from app.adapters.base import AuthProviderPort
from app.core.config import get_settings


def get_auth_adapter() -> AuthProviderPort:
    provider = get_settings().effective_auth_provider
    if provider == "supabase":
        return SupabaseAuthAdapter()
    if provider == "aws":
        return CognitoAuthAdapter()
    return LocalJwtAuthAdapter()
