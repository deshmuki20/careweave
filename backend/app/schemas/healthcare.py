"""Personal Healthcare, Medical Records, and Wellness Reminders schemas."""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class HealthProfileUpdate(BaseModel):
    age: Optional[int] = Field(default=None, ge=0, le=130)
    blood_type: Optional[str] = Field(default=None, max_length=10)
    allergies: List[str] = Field(default_factory=list)
    chronic_conditions: List[str] = Field(default_factory=list)
    current_medications: List[str] = Field(default_factory=list)
    medical_history_notes: str = Field(default="", max_length=4000)
    emergency_trigger_keyword: str = Field(default="CODE RED", min_length=2, max_length=40)


class HealthProfileResponse(HealthProfileUpdate):
    user_id: str
    updated_at: str


class MedicalTermExplanation(BaseModel):
    term: str
    plain_explanation: str


class MedicalRecordResponse(BaseModel):
    record_id: str
    user_id: str
    title: str
    record_type: Literal["lab_report", "imaging", "discharge_summary", "prescription_note", "other"] = "lab_report"
    file_name: str
    file_size_bytes: int
    content_type: str
    storage_key: str
    extracted_text: str
    ai_summary: str
    terminology_explanations: List[MedicalTermExplanation] = Field(default_factory=list)
    disclaimer: str
    created_at: str


class TermExplainRequest(BaseModel):
    term_or_text: str = Field(..., min_length=2, max_length=2000)


class TermExplainResponse(BaseModel):
    original: str
    plain_language_summary: str
    explanations: List[MedicalTermExplanation]
    disclaimer: str


class ReminderCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=150)
    category: Literal["medication", "hydration", "checkup", "exercise", "followup", "wellness"] = "wellness"
    schedule_time: str = Field(..., min_length=2, max_length=80)
    notes: str = Field(default="", max_length=500)


class ReminderResponse(ReminderCreate):
    reminder_id: str
    user_id: str
    completed: bool = False
    created_at: str
