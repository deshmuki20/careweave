"""Local JWT + bcrypt AuthProviderPort implementation for zero-credential development and testing."""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple

from fastapi import HTTPException, status
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.adapters.base import AuthProviderPort
from app.adapters.database.factory import get_repository
from app.core.config import get_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


class LocalJwtAuthAdapter(AuthProviderPort):
    """Local HS256 JWT + bcrypt authentication backed by the configured DatabaseRepositoryPort."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _issue_token(self, user_id: str, email: str, role: str, full_name: str) -> str:
        expire = datetime.now(timezone.utc) + timedelta(minutes=self.settings.access_token_expire_minutes)
        payload = {
            "sub": user_id,
            "email": email,
            "role": role,
            "name": full_name,
            "exp": expire,
            "iat": datetime.now(timezone.utc),
            "iss": "careweave-local-auth",
        }
        return jwt.encode(payload, self.settings.jwt_secret_key, algorithm=self.settings.jwt_algorithm)

    def register_user(
        self,
        full_name: str,
        email: str,
        password: str,
        phone: Optional[str] = None,
    ) -> Tuple[str, Dict[str, Any]]:
        users_repo = get_repository("users")
        email_lower = email.lower().strip()

        existing = [u for u in users_repo.scan_all() if u.get("email", "").lower() == email_lower]
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        now = datetime.now(timezone.utc).isoformat()
        user_id = f"usr_{uuid.uuid4().hex[:12]}"
        user_doc = {
            "user_id": user_id,
            "full_name": full_name,
            "email": email_lower,
            "password_hash": hash_password(password),
            "role": "patient",
            "phone": phone,
            "created_at": now,
        }
        users_repo.put_item(user_doc)

        get_repository("health_profiles").put_item(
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

        token = self._issue_token(user_id, email_lower, "patient", full_name)
        return token, user_doc

    def login_user(self, email: str, password: str) -> Tuple[str, Dict[str, Any]]:
        users_repo = get_repository("users")
        email_lower = email.lower().strip()
        user_doc = next((u for u in users_repo.scan_all() if u.get("email", "").lower() == email_lower), None)

        if not user_doc or not verify_password(password, user_doc.get("password_hash") or ""):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

        token = self._issue_token(
            user_id=user_doc["user_id"],
            email=user_doc["email"],
            role=user_doc.get("role", "patient"),
            full_name=user_doc["full_name"],
        )
        return token, user_doc

    def verify_token(self, token: str) -> Dict[str, Any]:
        try:
            claims = jwt.decode(token, self.settings.jwt_secret_key, algorithms=[self.settings.jwt_algorithm])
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
