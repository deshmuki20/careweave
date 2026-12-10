"""Users router for account management."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.adapters.dynamodb_adapter import get_repository
from app.core.security import get_current_user, sanitize_text
from app.schemas.auth import UpdateUserRequest, UserResponse

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
def read_profile(current_user: dict = Depends(get_current_user)):
    user_doc = get_repository("users").get_item(current_user["user_id"])
    if not user_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return UserResponse(**user_doc)


@router.put("/me", response_model=UserResponse)
def update_profile(payload: UpdateUserRequest, current_user: dict = Depends(get_current_user)):
    repo = get_repository("users")
    user_doc = repo.get_item(current_user["user_id"])
    if not user_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if payload.full_name is not None:
        user_doc["full_name"] = sanitize_text(payload.full_name, 120)
    if payload.phone is not None:
        user_doc["phone"] = sanitize_text(payload.phone, 30)

    repo.put_item(user_doc)
    return UserResponse(**user_doc)
