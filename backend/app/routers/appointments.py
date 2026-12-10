"""Appointment Management router."""

import uuid
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from app.adapters.cloudwatch_adapter import AuditAndMonitoringAdapter
from app.adapters.dynamodb_adapter import get_repository
from app.adapters.sns_adapter import NotificationAdapter
from app.core.security import get_current_user, sanitize_text
from app.schemas.doctors import (
    AppointmentCreateRequest,
    AppointmentResponse,
    AppointmentStatusUpdate,
)

router = APIRouter(prefix="/appointments", tags=["Appointments"])


@router.get("", response_model=List[AppointmentResponse])
def list_appointments(current_user: dict = Depends(get_current_user)):
    items = get_repository("appointments").query_by_pk(current_user["user_id"])
    items.sort(key=lambda a: a.get("created_at", ""), reverse=True)
    return [AppointmentResponse(**a) for a in items]


@router.post("", response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED)
def book_appointment(payload: AppointmentCreateRequest, current_user: dict = Depends(get_current_user)):
    doc = get_repository("doctors").get_item(payload.doctor_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected sample doctor not found.")

    user_id = current_user["user_id"]
    now = datetime.now(timezone.utc).isoformat()
    appt_id = f"apt_{uuid.uuid4().hex[:10]}"
    slot = sanitize_text(payload.preferred_slot, 80)

    item = {
        "user_id": user_id,
        "appointment_id": appt_id,
        "doctor_id": doc["doctor_id"],
        "doctor_name": doc["full_name"],
        "specialty": doc["specialty"],
        "hospital_name": doc["hospital_name"],
        "preferred_slot": slot,
        "reason": sanitize_text(payload.reason, 1000),
        "consultation_type": payload.consultation_type,
        "share_health_summary_consent": payload.share_health_summary_consent,
        "status": "pending",
        "notes": "Sample appointment request submitted.",
        "is_sample_data": True,
        "created_at": now,
        "updated_at": now,
    }
    get_repository("appointments").put_item(item)

    if payload.create_followup_reminder:
        get_repository("reminders").put_item(
            {
                "user_id": user_id,
                "reminder_id": f"rem_{uuid.uuid4().hex[:10]}",
                "title": f"Appointment Follow-up: {doc['full_name']}",
                "category": "followup",
                "schedule_time": slot,
                "notes": f"Sample consultation at {doc['hospital_name']}",
                "completed": False,
                "created_at": now,
            }
        )

    NotificationAdapter().send_notification(
        user_id=user_id,
        title="Appointment Request Received",
        message=f"Your sample appointment request with {doc['full_name']} ({slot}) is currently pending.",
        domain="doctor_coordination",
    )
    AuditAndMonitoringAdapter().record_audit(
        user_id, current_user.get("role", "patient"), "appointment_requested", "Appointment", appt_id, {"doctor_id": doc["doctor_id"]}
    )
    return AppointmentResponse(**item)


@router.patch("/{appointment_id}/status", response_model=AppointmentResponse)
def update_appointment_status(
    appointment_id: str,
    payload: AppointmentStatusUpdate,
    current_user: dict = Depends(get_current_user),
):
    repo = get_repository("appointments")
    item = repo.get_item(current_user["user_id"], appointment_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")

    item["status"] = payload.status
    if payload.notes is not None:
        item["notes"] = sanitize_text(payload.notes, 500)
    item["updated_at"] = datetime.now(timezone.utc).isoformat()
    repo.put_item(item)

    NotificationAdapter().send_notification(
        user_id=current_user["user_id"],
        title=f"Appointment {payload.status.title()}",
        message=f"Appointment with {item['doctor_name']} ({item['preferred_slot']}) is now '{payload.status}'.",
        domain="doctor_coordination",
    )
    return AppointmentResponse(**item)
