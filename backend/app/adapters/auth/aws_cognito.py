"""Optional AWS Cognito AuthProviderPort stub (deferred extension when AWS account is available)."""

from typing import Any, Dict, Optional, Tuple

import httpx
from fastapi import HTTPException, status
from jose import JWTError, jwt

from app.adapters.base import AuthProviderPort
from app.core.config import get_settings

_cognito_jwks_cache: Dict[str, Any] = {}


class CognitoAuthAdapter(AuthProviderPort):
    """Amazon Cognito JWT verification adapter kept for future AWS re-integration."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def register_user(
        self,
        full_name: str,
        email: str,
        password: str,
        phone: Optional[str] = None,
    ) -> Tuple[str, Dict[str, Any]]:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="AWS Cognito registration is deferred; use Supabase Auth or Cognito Hosted UI.",
        )

    def login_user(self, email: str, password: str) -> Tuple[str, Dict[str, Any]]:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="AWS Cognito login is deferred; use Supabase Auth or Cognito Hosted UI.",
        )

    def _fetch_jwks(self) -> Dict[str, Any]:
        key = f"{self.settings.cognito_region}:{self.settings.cognito_user_pool_id}"
        if key in _cognito_jwks_cache:
            return _cognito_jwks_cache[key]
        url = (
            f"https://cognito-idp.{self.settings.cognito_region}.amazonaws.com/"
            f"{self.settings.cognito_user_pool_id}/.well-known/jwks.json"
        )
        with httpx.Client(timeout=5.0) as client:
            resp = client.get(url)
            resp.raise_for_status()
            data = resp.json()
            _cognito_jwks_cache[key] = data
            return data

    def verify_token(self, token: str) -> Dict[str, Any]:
        try:
            jwks = self._fetch_jwks()
            headers = jwt.get_unverified_header(token)
            kid = headers.get("kid")
            key = next((k for k in jwks.get("keys", []) if k.get("kid") == kid), None)
            if not key:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Cognito signing key.")
            claims = jwt.decode(
                token,
                key,
                algorithms=["RS256"],
                audience=self.settings.cognito_app_client_id or None,
                options={"verify_aud": bool(self.settings.cognito_app_client_id)},
            )
            groups = claims.get("cognito:groups", [])
            return {
                "user_id": claims["sub"],
                "email": claims.get("email", ""),
                "role": "admin" if "admin" in groups else "patient",
                "name": claims.get("name", claims.get("email", "")),
            }
        except JWTError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Cognito token.") from exc
