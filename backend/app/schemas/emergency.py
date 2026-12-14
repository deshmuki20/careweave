"""Emergency assistance, SOS, emergency contacts, and facility schemas."""

from typing import Literal, Optional

from pydantic import BaseModel, Field


class EmergencyContactCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    relationship: str = Field(..., min_length=2, max_length=60)
    phone: str = Field(..., min_length=5, max_length=30)
    notify_on_sos: bool = True


class EmergencyContactResponse(EmergencyContactCreate):
    contact_id: str
    user_id: str
    created_at: str


class EmergencyTriggerRequest(BaseModel):
    trigger_type: Literal["one_tap_sos", "keyword_trigger", "ai_routed"] = "one_tap_sos"
    severity: Literal["high", "critical", "urgent"] = "high"
    description: str = Field(default="User requested urgent emergency assistance", max_length=1000)
    user_confirmed: bool = Field(
        ...,
        description="Must be true to protect against accidental SOS triggers.",
    )
    location_consent: bool = False
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    location_label: Optional[str] = Field(default=None, max_length=200)


class EmergencyStatusUpdate(BaseModel):
    status: Literal["acknowledged", "resolved", "cancelled"]
    resolution_notes: Optional[str] = Field(default=None, max_length=500)


class EmergencyRequestResponse(BaseModel):
    request_id: str
    user_id: str
    trigger_type: str
    severity: str
    description: str
    user_confirmed: bool
    location_consent: bool
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_label: Optional[str] = None
    status: Literal["awaiting_confirmation", "active", "acknowledged", "resolved", "cancelled"]
    contacts_notified_count: int = 0
    prototype_notice: str
    created_at: str
    updated_at: str


class EmergencyFacilityResponse(BaseModel):
    facility_id: str
    name: str
    facility_type: Literal["emergency_hospital", "urgent_care", "trauma_center"]
    address: str
    phone: str
    latitude: float
    longitude: float
    open_24_7: bool
    distance_km: Optional[float] = None
    is_sample_data: bool = True
