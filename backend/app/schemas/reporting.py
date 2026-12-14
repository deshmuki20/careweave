"""Public Healthcare Reporting and Admin Review schemas."""

from typing import Literal, Optional

from pydantic import BaseModel, Field


ReportCategory = Literal[
    "sanitation",
    "wait_times",
    "billing_transparency",
    "equipment_shortage",
    "accessibility",
    "staff_conduct",
    "medication_availability",
    "other",
]

ReportStatus = Literal[
    "submitted",
    "under_review",
    "investigation_scheduled",
    "resolved",
    "dismissed",
]


class HealthcareReportCreate(BaseModel):
    category: ReportCategory
    facility_or_subject: str = Field(..., min_length=2, max_length=200)
    description: str = Field(..., min_length=10, max_length=3000)
    location_consent: bool = False
    location_text: Optional[str] = Field(default=None, max_length=200)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    user_confirmed: bool = Field(
        ...,
        description="Human confirmation acknowledging report will undergo authorized human review.",
    )


class HealthcareReportReviewUpdate(BaseModel):
    status: ReportStatus
    reviewer_notes: str = Field(..., min_length=3, max_length=1500)


class HealthcareReportResponse(BaseModel):
    report_id: str
    tracking_id: str
    user_id: str
    category: ReportCategory
    facility_or_subject: str
    description: str
    location_consent: bool
    location_text: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    evidence_file_name: Optional[str] = None
    evidence_storage_key: Optional[str] = None
    status: ReportStatus
    reviewer_notes: Optional[str] = None
    reviewed_by: Optional[str] = None
    human_review_notice: str
    created_at: str
    updated_at: str
