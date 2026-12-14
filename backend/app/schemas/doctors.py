"""Doctor discovery and appointment coordination schemas."""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class DoctorResponse(BaseModel):
    doctor_id: str
    full_name: str
    specialty: str
    hospital_name: str
    city: str
    latitude: float
    longitude: float
    years_experience: int
    bio: str
    languages: List[str]
    available_slots: List[str]
    rating: float
    consultation_mode: Literal["in_person", "telehealth", "hybrid"]
    is_sample_data: bool = True


class AppointmentCreateRequest(BaseModel):
    doctor_id: str = Field(..., min_length=1, max_length=80)
    preferred_slot: str = Field(..., min_length=3, max_length=80)
    reason: str = Field(..., min_length=5, max_length=1000)
    consultation_type: Literal["in_person", "telehealth"] = "in_person"
    share_health_summary_consent: bool = False
    create_followup_reminder: bool = True


class AppointmentStatusUpdate(BaseModel):
    status: Literal["pending", "confirmed", "completed", "cancelled"]
    notes: Optional[str] = Field(default=None, max_length=500)


class AppointmentResponse(BaseModel):
    appointment_id: str
    user_id: str
    doctor_id: str
    doctor_name: str
    specialty: str
    hospital_name: str
    preferred_slot: str
    reason: str
    consultation_type: Literal["in_person", "telehealth"]
    share_health_summary_consent: bool
    status: Literal["pending", "confirmed", "completed", "cancelled"]
    notes: Optional[str] = None
    is_sample_data: bool = True
    created_at: str
    updated_at: str
