"""Authentication, RBAC, Cognito/Local JWT verification, and input sanitization."""
from fastapi import Depends, Header, HTTPException, status
import uuid
import html
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import Settings, get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer_scheme = HTTPBearer(auto_error=False)

_jwks_cache: Dict[str, Any] = {}


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against its bcrypt hash."""
    return pwd_context.verify(plain_password, hashed_password)


def sanitize_text(value: str, max_length: int = 5000) -> str:
    """Sanitize user-supplied text by trimming, stripping control chars, and escaping HTML."""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", value.strip())
    cleaned = html.escape(cleaned, quote=False)
    return cleaned[:max_length]


def create_local_access_token(
    user_id: str,
    email: str,
    role: str = "patient",
    full_name: str = "",
    settings: Optional[Settings] = None,
) -> str:
    """Issue a signed JWT for local development / non-Cognito adapter mode."""
    cfg = settings or get_settings()
    expire = datetime.now(timezone.utc) + timedelta(minutes=cfg.access_token_expire_minutes)
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "name": full_name,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "iss": "careweave-local-auth",
    }
    return jwt.encode(payload, cfg.jwt_secret_key, algorithm=cfg.jwt_algorithm)


def _fetch_cognito_jwks(region: str, user_pool_id: str) -> Dict[str, Any]:
    cache_key = f"{region}:{user_pool_id}"
    if cache_key in _jwks_cache:
        return _jwks_cache[cache_key]
    url = f"https://cognito-idp.{region}.amazonaws.com/{user_pool_id}/.well-known/jwks.json"
    with httpx.Client(timeout=5.0) as client:
        resp = client.get(url)
        resp.raise_for_status()
        jwks = resp.json()
        _jwks_cache[cache_key] = jwks
        return jwks


def decode_access_token(token: str, settings: Optional[Settings] = None) -> Dict[str, Any]:
    """Decode and validate either a Cognito JWT or a local adapter JWT."""
    cfg = settings or get_settings()
    if cfg.cognito_user_pool_id and not cfg.use_local_adapters:
        try:
            jwks = _fetch_cognito_jwks(cfg.cognito_region, cfg.cognito_user_pool_id)
            headers = jwt.get_unverified_header(token)
            kid = headers.get("kid")
            key = next((k for k in jwks.get("keys", []) if k.get("kid") == kid), None)
            if not key:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid Cognito signing key",
                )
            claims = jwt.decode(
                token,
                key,
                algorithms=["RS256"],
                audience=cfg.cognito_app_client_id or None,
                options={"verify_aud": bool(cfg.cognito_app_client_id)},
            )
            groups = claims.get("cognito:groups", [])
            role = "admin" if "admin" in groups else "patient"
            return {
                "user_id": claims["sub"],
                "email": claims.get("email", ""),
                "role": role,
                "name": claims.get("name", claims.get("email", "")),
            }
        except JWTError as exc:
            logger.warning("Cognito JWT validation failed", extra={"extra_fields": {"error": str(exc)}})
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired authentication token",
            ) from exc

    # Local JWT verification
    try:
        claims = jwt.decode(token, cfg.jwt_secret_key, algorithms=[cfg.jwt_algorithm])
        return {
            "user_id": claims["sub"],
            "email": claims.get("email", ""),
            "role": claims.get("role", "patient"),
            "name": claims.get("name", ""),
        }
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        ) from exc


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
    guest_id: Optional[str] = Header(default=None, alias="X-Guest-ID"),
) -> Dict[str, Any]:
    """Support authenticated users and isolated prototype guest sessions."""

    if credentials and credentials.credentials:
        return decode_access_token(credentials.credentials, settings)

    if guest_id:
        try:
            valid_guest_id = str(uuid.UUID(guest_id))
        except (ValueError, AttributeError):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid guest session ID",
            )

        return {
            "user_id": f"guest_{valid_guest_id}",
            "email": "guest@careweave.demo",
            "role": "guest",
            "name": "Guest User",
        }

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Guest session or authentication credentials required",
    )

async def require_admin(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """RBAC guard ensuring only authorized admin reviewers access admin routes."""
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator authorization is required for this action",
        )
    return current_user
