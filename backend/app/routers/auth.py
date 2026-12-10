"""Authentication router: register, login, current user."""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status

from app.adapters.cloudwatch_adapter import AuditAndMonitoringAdapter
from app.adapters.dynamodb_adapter import get_repository
from app.core.security import (
    create_local_access_token,
    get_current_user,
    hash_password,
    sanitize_text,
    verify_password,
)
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: RegisterRequest):
    users_repo = get_repository("users")
    email_lower = payload.email.lower().strip()

    existing = [u for u in users_repo.scan_all() if u.get("email", "").lower() == email_lower]
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    now = datetime.now(timezone.utc).isoformat()
    user_id = f"usr_{uuid.uuid4().hex[:12]}"
    user_doc = {
        "user_id": user_id,
        "full_name": sanitize_text(payload.full_name, 120),
        "email": email_lower,
        "password_hash": hash_password(payload.password),
        "role": "patient",
        "phone": sanitize_text(payload.phone, 30) if payload.phone else None,
        "created_at": now,
    }
    users_repo.put_item(user_doc)

    # Initialize empty HealthProfile for the new user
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

    AuditAndMonitoringAdapter().record_audit(user_id, "patient", "user_registered", "User", user_id, {})
    token = create_local_access_token(user_id=user_id, email=email_lower, role="patient", full_name=user_doc["full_name"])

    return AuthResponse(
        access_token=token,
        user=UserResponse(
            user_id=user_id,
            full_name=user_doc["full_name"],
            email=user_doc["email"],
            role="patient",
            phone=user_doc["phone"],
            created_at=now,
        ),
    )


@router.post("/login", response_model=AuthResponse)
def login_user(payload: LoginRequest):
    users_repo = get_repository("users")
    email_lower = payload.email.lower().strip()
    user_doc = next((u for u in users_repo.scan_all() if u.get("email", "").lower() == email_lower), None)

    if not user_doc or not verify_password(payload.password, user_doc.get("password_hash", "")):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    token = create_local_access_token(
        user_id=user_doc["user_id"],
        email=user_doc["email"],
        role=user_doc.get("role", "patient"),
        full_name=user_doc["full_name"],
    )
    AuditAndMonitoringAdapter().record_audit(
        user_doc["user_id"], user_doc.get("role", "patient"), "user_login", "User", user_doc["user_id"], {}
    )
    return AuthResponse(
        access_token=token,
        user=UserResponse(
            user_id=user_doc["user_id"],
            full_name=user_doc["full_name"],
            email=user_doc["email"],
            role=user_doc.get("role", "patient"),
            phone=user_doc.get("phone"),
            created_at=user_doc["created_at"],
        ),
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: dict = Depends(get_current_user)):
    user_doc = get_repository("users").get_item(current_user["user_id"])
    if not user_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User account not found.")
    return UserResponse(
        user_id=user_doc["user_id"],
        full_name=user_doc["full_name"],
        email=user_doc["email"],
        role=user_doc.get("role", "patient"),
        phone=user_doc.get("phone"),
        created_at=user_doc["created_at"],
    )
