"""Emergency Assistance router: Contacts CRUD, confirmed SOS trigger, status tracking, and facilities."""

import math
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.adapters.cloudwatch_adapter import AuditAndMonitoringAdapter
from app.adapters.dynamodb_adapter import get_repository
from app.adapters.sns_adapter import NotificationAdapter
from app.core.security import get_current_user, sanitize_text
from app.schemas.emergency import (
    EmergencyContactCreate,
    EmergencyContactResponse,
    EmergencyFacilityResponse,
    EmergencyRequestResponse,
    EmergencyStatusUpdate,
    EmergencyTriggerRequest,
)
from app.services.ai_service import EMERGENCY_PROTOTYPE_NOTICE
from app.services.seed_service import SAMPLE_EMERGENCY_FACILITIES

router = APIRouter(prefix="/emergency", tags=["Emergency Assistance"])


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon / 2) ** 2
    )
    return round(2 * r * math.asin(math.sqrt(a)), 2)


@router.get("/contacts", response_model=List[EmergencyContactResponse])
def list_emergency_contacts(current_user: dict = Depends(get_current_user)):
    items = get_repository("emergency_contacts").query_by_pk(current_user["user_id"])
    return [EmergencyContactResponse(**c) for c in items]


@router.post("/contacts", response_model=EmergencyContactResponse, status_code=status.HTTP_201_CREATED)
def add_emergency_contact(payload: EmergencyContactCreate, current_user: dict = Depends(get_current_user)):
    user_id = current_user["user_id"]
    now = datetime.now(timezone.utc).isoformat()
    contact_id = f"ec_{uuid.uuid4().hex[:10]}"
    item = {
        "user_id": user_id,
        "contact_id": contact_id,
        "name": sanitize_text(payload.name, 120),
        "relationship": sanitize_text(payload.relationship, 60),
        "phone": sanitize_text(payload.phone, 30),
        "notify_on_sos": payload.notify_on_sos,
        "created_at": now,
    }
    get_repository("emergency_contacts").put_item(item)
    return EmergencyContactResponse(**item)


@router.delete("/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_emergency_contact(contact_id: str, current_user: dict = Depends(get_current_user)):
    deleted = get_repository("emergency_contacts").delete_item(current_user["user_id"], contact_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emergency contact not found.")


@router.get("/requests", response_model=List[EmergencyRequestResponse])
def list_emergency_requests(current_user: dict = Depends(get_current_user)):
    items = get_repository("emergency_requests").query_by_pk(current_user["user_id"])
    items.sort(key=lambda r: r.get("created_at", ""), reverse=True)
    return [EmergencyRequestResponse(**r) for r in items]


@router.post("/sos", response_model=EmergencyRequestResponse, status_code=status.HTTP_201_CREATED)
def trigger_sos(payload: EmergencyTriggerRequest, current_user: dict = Depends(get_current_user)):
    if not payload.user_confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit user confirmation (user_confirmed=true) is required to prevent accidental SOS triggers.",
        )

    user_id = current_user["user_id"]
    now = datetime.now(timezone.utc).isoformat()
    req_id = f"sos_{uuid.uuid4().hex[:10]}"

    contacts = get_repository("emergency_contacts").query_by_pk(user_id)
    notify_contacts = [c for c in contacts if c.get("notify_on_sos", True)]

    lat = payload.latitude if payload.location_consent else None
    lon = payload.longitude if payload.location_consent else None
    loc_label = sanitize_text(payload.location_label, 200) if (payload.location_consent and payload.location_label) else None

    item = {
        "user_id": user_id,
        "request_id": req_id,
        "trigger_type": payload.trigger_type,
        "severity": payload.severity,
        "description": sanitize_text(payload.description, 1000),
        "user_confirmed": True,
        "location_consent": payload.location_consent,
        "latitude": lat,
        "longitude": lon,
        "location_label": loc_label,
        "status": "active",
        "contacts_notified_count": len(notify_contacts),
        "prototype_notice": EMERGENCY_PROTOTYPE_NOTICE,
        "created_at": now,
        "updated_at": now,
    }
    get_repository("emergency_requests").put_item(item)

    NotificationAdapter().send_notification(
        user_id=user_id,
        title="Prototype Emergency SOS Active",
        message=(
            f"SOS request {req_id} created ({payload.severity}). "
            f"{len(notify_contacts)} emergency contact(s) notified in prototype mode."
        ),
        domain="emergency",
        is_emergency=True,
    )
    AuditAndMonitoringAdapter().record_audit(
        user_id,
        current_user.get("role", "patient"),
        "sos_triggered",
        "EmergencyRequest",
        req_id,
        {"location_consent": payload.location_consent, "contacts_notified": len(notify_contacts)},
    )
    return EmergencyRequestResponse(**item)


@router.patch("/requests/{request_id}/status", response_model=EmergencyRequestResponse)
def update_emergency_status(
    request_id: str,
    payload: EmergencyStatusUpdate,
    current_user: dict = Depends(get_current_user),
):
    repo = get_repository("emergency_requests")
    item = repo.get_item(current_user["user_id"], request_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emergency request not found.")
    item["status"] = payload.status
    item["updated_at"] = datetime.now(timezone.utc).isoformat()
    if payload.resolution_notes:
        item["description"] = f"{item['description']} | Note: {sanitize_text(payload.resolution_notes, 300)}"
    repo.put_item(item)
    AuditAndMonitoringAdapter().record_audit(
        current_user["user_id"],
        current_user.get("role", "patient"),
        f"sos_{payload.status}",
        "EmergencyRequest",
        request_id,
        {},
    )
    return EmergencyRequestResponse(**item)


@router.get("/facilities", response_model=List[EmergencyFacilityResponse])
def list_nearby_facilities(
    lat: Optional[float] = Query(default=None, ge=-90, le=90),
    lon: Optional[float] = Query(default=None, ge=-180, le=180),
    current_user: dict = Depends(get_current_user),
):
    results: List[EmergencyFacilityResponse] = []
    for fac in SAMPLE_EMERGENCY_FACILITIES:
        entry = dict(fac)
        if lat is not None and lon is not None:
            entry["distance_km"] = _haversine_km(lat, lon, fac["latitude"], fac["longitude"])
        else:
            entry["distance_km"] = None
        results.append(EmergencyFacilityResponse(**entry))

    if lat is not None and lon is not None:
        results.sort(key=lambda f: f.distance_km if f.distance_km is not None else 9999.0)
    return results
