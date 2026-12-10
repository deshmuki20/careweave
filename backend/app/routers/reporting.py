"""Public Healthcare Reporting & Admin Review Dashboard router."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status

from app.adapters.cloudwatch_adapter import AuditAndMonitoringAdapter
from app.adapters.dynamodb_adapter import get_repository
from app.adapters.s3_adapter import StorageAdapter
from app.adapters.sns_adapter import NotificationAdapter
from app.core.security import get_current_user, require_admin, sanitize_text
from app.schemas.notifications import AuditLogResponse
from app.schemas.reporting import (
    HealthcareReportResponse,
    HealthcareReportReviewUpdate,
)
from app.services.ai_service import PUBLIC_REPORT_NOTICE

router = APIRouter(prefix="/reports", tags=["Public Healthcare Reporting"])

VALID_CATEGORIES = {
    "sanitation",
    "wait_times",
    "billing_transparency",
    "equipment_shortage",
    "accessibility",
    "staff_conduct",
    "medication_availability",
    "other",
}


@router.get("/my", response_model=List[HealthcareReportResponse])
def list_my_reports(current_user: dict = Depends(get_current_user)):
    user_id = current_user["user_id"]
    reports = [r for r in get_repository("healthcare_reports").scan_all() if r.get("user_id") == user_id]
    reports.sort(key=lambda r: r.get("created_at", ""), reverse=True)
    return [HealthcareReportResponse(**r) for r in reports]


@router.get("/track/{tracking_id}", response_model=HealthcareReportResponse)
def track_report(tracking_id: str, current_user: dict = Depends(get_current_user)):
    clean_id = tracking_id.strip().upper()
    all_reports = get_repository("healthcare_reports").scan_all()
    match = next((r for r in all_reports if r.get("tracking_id", "").upper() == clean_id), None)
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tracking ID not found.")
    if match.get("user_id") != current_user["user_id"] and current_user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this report.")
    return HealthcareReportResponse(**match)


@router.post("", response_model=HealthcareReportResponse, status_code=status.HTTP_201_CREATED)
async def submit_healthcare_report(
    category: str = Form(...),
    facility_or_subject: str = Form(..., min_length=2, max_length=200),
    description: str = Form(..., min_length=10, max_length=3000),
    user_confirmed: bool = Form(...),
    location_consent: bool = Form(default=False),
    location_text: Optional[str] = Form(default=None),
    latitude: Optional[float] = Form(default=None),
    longitude: Optional[float] = Form(default=None),
    evidence: Optional[UploadFile] = File(default=None),
    current_user: dict = Depends(get_current_user),
):
    if not user_confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Human confirmation is required before submitting a public healthcare report.",
        )

    safe_cat = category if category in VALID_CATEGORIES else "other"
    user_id = current_user["user_id"]
    evidence_name = None
    evidence_key = None

    if evidence is not None and evidence.filename:
        storage_key, safe_name, _, _, _ = await StorageAdapter().validate_and_store(
            upload=evidence, user_id=user_id, folder="report_evidence"
        )
        evidence_name = safe_name
        evidence_key = storage_key

    now = datetime.now(timezone.utc).isoformat()
    report_id = f"rpt_{uuid.uuid4().hex[:10]}"
    tracking_id = f"CW-RPT-{uuid.uuid4().hex[:4].upper()}"

    doc = {
        "report_id": report_id,
        "tracking_id": tracking_id,
        "user_id": user_id,
        "category": safe_cat,
        "facility_or_subject": sanitize_text(facility_or_subject, 200),
        "description": sanitize_text(description, 3000),
        "location_consent": location_consent,
        "location_text": sanitize_text(location_text, 200) if (location_consent and location_text) else None,
        "latitude": latitude if location_consent else None,
        "longitude": longitude if location_consent else None,
        "evidence_file_name": evidence_name,
        "evidence_storage_key": evidence_key,
        "status": "submitted",
        "reviewer_notes": None,
        "reviewed_by": None,
        "human_review_notice": PUBLIC_REPORT_NOTICE,
        "created_at": now,
        "updated_at": now,
    }
    get_repository("healthcare_reports").put_item(doc)

    NotificationAdapter().send_notification(
        user_id=user_id,
        title="Healthcare Report Submitted",
        message=f"Your report ({tracking_id}) has been logged for authorized human review.",
        domain="public_reporting",
    )
    AuditAndMonitoringAdapter().record_audit(
        user_id, current_user.get("role", "patient"), "report_submitted", "HealthcareReport", report_id, {"tracking_id": tracking_id}
    )
    return HealthcareReportResponse(**doc)


@router.get("/{report_id}/evidence")
def download_evidence(report_id: str, current_user: dict = Depends(get_current_user)):
    report = get_repository("healthcare_reports").get_item(report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    if report.get("user_id") != current_user["user_id"] and current_user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this evidence.")
    key = report.get("evidence_storage_key")
    if not key:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No evidence file attached.")
    raw = StorageAdapter().read_bytes(key)
    return Response(
        content=raw,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{report.get("evidence_file_name", "evidence")}"'},
    )


# --- Authorized Human Admin Review Endpoints ---


@router.get("/admin/all", response_model=List[HealthcareReportResponse])
def admin_list_all_reports(admin_user: dict = Depends(require_admin)):
    reports = get_repository("healthcare_reports").scan_all()
    reports.sort(key=lambda r: r.get("created_at", ""), reverse=True)
    return [HealthcareReportResponse(**r) for r in reports]


@router.patch("/admin/{report_id}", response_model=HealthcareReportResponse)
def admin_review_report(
    report_id: str,
    payload: HealthcareReportReviewUpdate,
    admin_user: dict = Depends(require_admin),
):
    repo = get_repository("healthcare_reports")
    report = repo.get_item(report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

    report["status"] = payload.status
    report["reviewer_notes"] = sanitize_text(payload.reviewer_notes, 1500)
    report["reviewed_by"] = admin_user["user_id"]
    report["updated_at"] = datetime.now(timezone.utc).isoformat()
    repo.put_item(report)

    NotificationAdapter().send_notification(
        user_id=report["user_id"],
        title=f"Report {report['tracking_id']} Updated",
        message=f"An authorized reviewer updated your report status to '{payload.status.replace('_', ' ')}'.",
        domain="public_reporting",
    )
    AuditAndMonitoringAdapter().record_audit(
        admin_user["user_id"],
        "admin",
        "admin_report_reviewed",
        "HealthcareReport",
        report_id,
        {"new_status": payload.status, "tracking_id": report["tracking_id"]},
    )
    return HealthcareReportResponse(**report)


@router.get("/admin/stats")
def admin_platform_stats(admin_user: dict = Depends(require_admin)) -> Dict[str, Any]:
    reports = get_repository("healthcare_reports").scan_all()
    emergencies = get_repository("emergency_requests").scan_all()
    appointments = get_repository("appointments").scan_all()
    users = get_repository("users").scan_all()
    return {
        "total_users": len(users),
        "total_reports": len(reports),
        "reports_pending_review": len([r for r in reports if r.get("status") in {"submitted", "under_review"}]),
        "active_emergencies": len([e for e in emergencies if e.get("status") == "active"]),
        "total_appointments": len(appointments),
    }


@router.get("/admin/audit-logs", response_model=List[AuditLogResponse])
def admin_audit_logs(admin_user: dict = Depends(require_admin)):
    logs = get_repository("audit_logs").scan_all()
    logs.sort(key=lambda l: l.get("created_at", ""), reverse=True)
    return [AuditLogResponse(**l) for l in logs[:100]]
