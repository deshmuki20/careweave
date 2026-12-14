"""Authentication router delegating to configured AuthProviderPort (Supabase Auth / Local JWT)."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.adapters.factory import get_auth_adapter, get_repository, get_telemetry_service
from app.core.security import get_current_user, sanitize_text
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: RegisterRequest):
    token, user_doc = get_auth_adapter().register_user(
        full_name=sanitize_text(payload.full_name, 120),
        email=payload.email,
        password=payload.password,
        phone=sanitize_text(payload.phone, 30) if payload.phone else None,
    )
    get_telemetry_service().record_audit(
        user_doc["user_id"], "patient", "user_registered", "User", user_doc["user_id"], {}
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


@router.post("/login", response_model=AuthResponse)
def login_user(payload: LoginRequest):
    token, user_doc = get_auth_adapter().login_user(email=payload.email, password=payload.password)
    get_telemetry_service().record_audit(
        user_doc["user_id"],
        user_doc.get("role", "patient"),
        "user_login",
        "User",
        user_doc["user_id"],
        {},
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
