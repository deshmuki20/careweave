"""Supabase Auth implementation of AuthProviderPort."""

from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple

import httpx
from fastapi import HTTPException, status
from jose import JWTError, jwt
from supabase import Client, create_client

from app.adapters.base import AuthProviderPort
from app.adapters.database.factory import get_repository
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
_supabase_jwks_cache: Dict[str, Any] = {}


class SupabaseAuthAdapter(AuthProviderPort):
    """Uses Supabase GoTrue Auth for registration, sign-in, and JWT verification."""

    def __init__(self) -> None:
        self.settings = get_settings()
        key = self.settings.supabase_service_role_key or self.settings.supabase_anon_key
        if not self.settings.supabase_url or not key:
            raise RuntimeError(
                "SUPABASE_URL and SUPABASE_ANON_KEY/SUPABASE_SERVICE_ROLE_KEY must be set when AUTH_PROVIDER='supabase'."
            )
        self._client: Client = create_client(self.settings.supabase_url, key)

    def _ensure_user_profile(
        self,
        user_id: str,
        email: str,
        full_name: str,
        phone: Optional[str] = None,
        default_role: str = "patient",
    ) -> Dict[str, Any]:
        users_repo = get_repository("users")
        existing = users_repo.get_item(user_id)
        now = datetime.now(timezone.utc).isoformat()
        if existing:
            return existing

        user_doc = {
            "user_id": user_id,
            "full_name": full_name or email.split("@")[0],
            "email": email.lower().strip(),
            "password_hash": None,
            "role": default_role,
            "phone": phone,
            "created_at": now,
        }
        users_repo.put_item(user_doc)

        profiles_repo = get_repository("health_profiles")
        if not profiles_repo.get_item(user_id):
            profiles_repo.put_item(
                {
                    "user_id": user_id,
                    "age": None,
                    "blood_type": None,
                    "allergies": [],
                    "chronic_conditions": [],
                    "current_medications": [],
                    "medical_history_notes": "",
                    "emergency_trigger_keyword": "CODE RED",
                    "updated_at": now,
                }
            )
        return user_doc

    def register_user(
        self,
        full_name: str,
        email: str,
        password: str,
        phone: Optional[str] = None,
    ) -> Tuple[str, Dict[str, Any]]:
        email_lower = email.lower().strip()
        try:
            if self.settings.supabase_service_role_key:
                # Admin create confirms user cleanly so API clients get an active session immediately
                created = self._client.auth.admin.create_user(
                    {
                        "email": email_lower,
                        "password": password,
                        "email_confirm": True,
                        "user_metadata": {"full_name": full_name, "phone": phone},
                    }
                )
                supa_user = created.user
                signed_in = self._client.auth.sign_in_with_password({"email": email_lower, "password": password})
                access_token = signed_in.session.access_token if signed_in.session else ""
            else:
                res = self._client.auth.sign_up(
                    {
                        "email": email_lower,
                        "password": password,
                        "options": {"data": {"full_name": full_name, "phone": phone}},
                    }
                )
                supa_user = res.user
                access_token = res.session.access_token if res.session else ""

            if not supa_user:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Supabase registration failed.")
            if not access_token:
                raise HTTPException(
                    status_code=status.HTTP_202_ACCEPTED,
                    detail="Account created. Please confirm your email in Supabase before signing in.",
                )

            user_doc = self._ensure_user_profile(
                user_id=str(supa_user.id),
                email=email_lower,
                full_name=full_name,
                phone=phone,
                default_role="patient",
            )
            return access_token, user_doc
        except HTTPException:
            raise
        except Exception as exc:
            msg = str(exc)
            code = status.HTTP_409_CONFLICT if "already" in msg.lower() else status.HTTP_400_BAD_REQUEST
            raise HTTPException(status_code=code, detail=f"Supabase Auth registration error: {msg}") from exc

    def login_user(self, email: str, password: str) -> Tuple[str, Dict[str, Any]]:
        email_lower = email.lower().strip()
        try:
            res = self._client.auth.sign_in_with_password({"email": email_lower, "password": password})
            if not res.session or not res.user:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

            meta = res.user.user_metadata or {}
            app_meta = res.user.app_metadata or {}
            role = "admin" if app_meta.get("role") == "admin" else "patient"
            user_doc = self._ensure_user_profile(
                user_id=str(res.user.id),
                email=res.user.email or email_lower,
                full_name=str(meta.get("full_name") or email_lower.split("@")[0]),
                phone=meta.get("phone"),
                default_role=role,
            )
            return res.session.access_token, user_doc
        except HTTPException:
            raise
        except Exception as exc:
            logger.warning("Supabase login failed", extra={"extra_fields": {"error": str(exc)}})
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.") from exc

    def _get_jwks(self) -> Dict[str, Any]:
        base = self.settings.supabase_url.rstrip("/")
        if base in _supabase_jwks_cache:
            return _supabase_jwks_cache[base]
        url = f"{base}/auth/v1/.well-known/jwks.json"
        with httpx.Client(timeout=5.0) as client:
            resp = client.get(url)
            resp.raise_for_status()
            data = resp.json()
            _supabase_jwks_cache[base] = data
            return data

    def verify_token(self, token: str) -> Dict[str, Any]:
        try:
            headers = jwt.get_unverified_header(token)
            alg = headers.get("alg", "HS256")

            if alg == "HS256" and self.settings.supabase_jwt_secret:
                claims = jwt.decode(
                    token,
                    self.settings.supabase_jwt_secret,
                    algorithms=["HS256"],
                    audience="authenticated",
                    options={"verify_aud": True},
                )
            else:
                jwks = self._get_jwks()
                kid = headers.get("kid")
                key = next((k for k in jwks.get("keys", []) if k.get("kid") == kid), None)
                if not key:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Invalid Supabase signing key.",
                    )
                claims = jwt.decode(
                    token,
                    key,
                    algorithms=[alg],
                    audience="authenticated",
                    options={"verify_aud": True},
                )

            user_id = claims["sub"]
            email = claims.get("email", "")
            user_meta = claims.get("user_metadata") or {}
            app_meta = claims.get("app_metadata") or {}

            # Resolve authoritative role from users table when present
            user_row = get_repository("users").get_item(user_id)
            role = (
                user_row.get("role")
                if user_row
                else ("admin" if app_meta.get("role") == "admin" else "patient")
            )
            return {
                "user_id": user_id,
                "email": email,
                "role": role or "patient",
                "name": (user_row or {}).get("full_name") or user_meta.get("full_name") or email,
            }
        except HTTPException:
            raise
        except JWTError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired Supabase authentication token",
            ) from exc
