"""Personal Healthcare router: Health profile, medical terminology explainer, and wellness reminders."""

import uuid
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from app.adapters.cloudwatch_adapter import AuditAndMonitoringAdapter
from app.adapters.dynamodb_adapter import get_repository
from app.core.security import get_current_user, sanitize_text
from app.schemas.healthcare import (
    HealthProfileResponse,
    HealthProfileUpdate,
    ReminderCreate,
    ReminderResponse,
    TermExplainRequest,
    TermExplainResponse,
)
from app.services.document_service import MedicalDocumentService

router = APIRouter(prefix="/healthcare", tags=["Personal Healthcare"])


@router.get("/profile", response_model=HealthProfileResponse)
def get_health_profile(current_user: dict = Depends(get_current_user)):
    user_id = current_user["user_id"]
    repo = get_repository("health_profiles")
    profile = repo.get_item(user_id)
    if not profile:
        now = datetime.now(timezone.utc).isoformat()
        profile = {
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
        repo.put_item(profile)
    return HealthProfileResponse(**profile)


@router.put("/profile", response_model=HealthProfileResponse)
def update_health_profile(payload: HealthProfileUpdate, current_user: dict = Depends(get_current_user)):
    user_id = current_user["user_id"]
    now = datetime.now(timezone.utc).isoformat()
    item = {
        "user_id": user_id,
        "age": payload.age,
        "blood_type": sanitize_text(payload.blood_type, 10) if payload.blood_type else None,
        "allergies": [sanitize_text(a, 100) for a in payload.allergies if a.strip()],
        "chronic_conditions": [sanitize_text(c, 120) for c in payload.chronic_conditions if c.strip()],
        "current_medications": [sanitize_text(m, 120) for m in payload.current_medications if m.strip()],
        "medical_history_notes": sanitize_text(payload.medical_history_notes, 4000),
        "emergency_trigger_keyword": sanitize_text(payload.emergency_trigger_keyword, 40) or "CODE RED",
        "updated_at": now,
    }
    get_repository("health_profiles").put_item(item)
    AuditAndMonitoringAdapter().record_audit(user_id, current_user.get("role", "patient"), "health_profile_updated", "HealthProfile", user_id, {})
    return HealthProfileResponse(**item)


@router.post("/explain-term", response_model=TermExplainResponse)
def explain_medical_terminology(payload: TermExplainRequest, current_user: dict = Depends(get_current_user)):
    service = MedicalDocumentService()
    cleaned = sanitize_text(payload.term_or_text, 2000)
    summary, terms, disclaimer = service.explain_text_or_term(cleaned)
    return TermExplainResponse(
        original=cleaned,
        plain_language_summary=summary,
        explanations=terms,
        disclaimer=disclaimer,
    )


@router.get("/reminders", response_model=List[ReminderResponse])
def list_reminders(current_user: dict = Depends(get_current_user)):
    items = get_repository("reminders").query_by_pk(current_user["user_id"])
    items.sort(key=lambda r: r.get("created_at", ""), reverse=True)
    return [ReminderResponse(**item) for item in items]


@router.post("/reminders", response_model=ReminderResponse, status_code=status.HTTP_201_CREATED)
def create_reminder(payload: ReminderCreate, current_user: dict = Depends(get_current_user)):
    user_id = current_user["user_id"]
    now = datetime.now(timezone.utc).isoformat()
    item = {
        "user_id": user_id,
        "reminder_id": f"rem_{uuid.uuid4().hex[:10]}",
        "title": sanitize_text(payload.title, 150),
        "category": payload.category,
        "schedule_time": sanitize_text(payload.schedule_time, 80),
        "notes": sanitize_text(payload.notes, 500),
        "completed": False,
        "created_at": now,
    }
    get_repository("reminders").put_item(item)
    return ReminderResponse(**item)


@router.patch("/reminders/{reminder_id}/toggle", response_model=ReminderResponse)
def toggle_reminder(reminder_id: str, current_user: dict = Depends(get_current_user)):
    repo = get_repository("reminders")
    item = repo.get_item(current_user["user_id"], reminder_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found.")
    item["completed"] = not bool(item.get("completed", False))
    repo.put_item(item)
    return ReminderResponse(**item)


@router.delete("/reminders/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reminder(reminder_id: str, current_user: dict = Depends(get_current_user)):
    deleted = get_repository("reminders").delete_item(current_user["user_id"], reminder_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found.")
