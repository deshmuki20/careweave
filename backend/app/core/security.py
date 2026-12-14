"""Security helpers: FastAPI auth dependency, RBAC guard, and input sanitization."""

import html
import re
from typing import Any, Dict, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.adapters.auth.factory import get_auth_adapter
from app.adapters.auth.local_auth import hash_password, verify_password

bearer_scheme = HTTPBearer(auto_error=False)


def sanitize_text(value: str, max_length: int = 5000) -> str:
    """Sanitize user-supplied text by trimming, stripping control chars, and escaping HTML."""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", value.strip())
    cleaned = html.escape(cleaned, quote=False)
    return cleaned[:max_length]


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Dict[str, Any]:
    """FastAPI dependency returning authenticated user claims from configured AuthProviderPort."""
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided",
        )
    return get_auth_adapter().verify_token(credentials.credentials)


async def require_admin(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """RBAC guard ensuring only authorized admin reviewers access admin routes."""
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator authorization is required for this action",
        )
    return current_user


__all__ = [
    "get_current_user",
    "hash_password",
    "require_admin",
    "sanitize_text",
    "verify_password",
]
