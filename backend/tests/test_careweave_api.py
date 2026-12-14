"""End-to-end automated API & LangGraph Orchestrator test suite for CareWeave AI."""

import io
import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client():
    with tempfile.TemporaryDirectory() as tmpdir:
        os.environ["INFRA_PROVIDER"] = "local"
        os.environ["LOCAL_DATA_DIR"] = str(Path(tmpdir) / "data")
        os.environ["LOCAL_STORAGE_DIR"] = str(Path(tmpdir) / "storage")
        os.environ["GROQ_API_KEY"] = ""
        os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest"

        from app.core.config import get_settings
        get_settings.cache_clear()

        from app.main import app
        with TestClient(app) as test_client:
            yield test_client


def test_adapter_factory_routing():
    from app.adapters.auth.local_auth import LocalJwtAuthAdapter
    from app.adapters.database.local_json import LocalJsonTableRepository
    from app.adapters.factory import (
        get_auth_adapter,
        get_notification_service,
        get_repository,
        get_storage_adapter,
        get_telemetry_service,
    )
    from app.adapters.storage.local_fs import LocalFileStorageAdapter

    assert isinstance(get_repository("users"), LocalJsonTableRepository)
    assert isinstance(get_storage_adapter(), LocalFileStorageAdapter)
    assert isinstance(get_auth_adapter(), LocalJwtAuthAdapter)
    assert get_notification_service() is not None
    assert get_telemetry_service() is not None


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_health_and_auth_and_rbac(client: TestClient):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"

    # Register fresh patient
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Samira Khan",
            "email": "samira@example.com",
            "password": "StrongPassword123!",
            "phone": "+1-555-0101",
        },
    )
    assert reg.status_code == 201
    patient_token = reg.json()["access_token"]

    # Patient must be blocked from Admin Review endpoints
    admin_check = client.get("/api/v1/reports/admin/all", headers=_auth_header(patient_token))
    assert admin_check.status_code == 403

    # Demo Admin can access Admin Review endpoints
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@careweave.ai", "password": "AdminCare123!"},
    )
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["access_token"]
    admin_reports = client.get("/api/v1/reports/admin/all", headers=_auth_header(admin_token))
    assert admin_reports.status_code == 200
    assert len(admin_reports.json()) >= 1


def test_personal_health_records_and_ownership(client: TestClient):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "patient@careweave.ai", "password": "CareWeave123!"},
    )
    assert login.status_code == 200
    token_a = login.json()["access_token"]

    # Update health profile
    prof = client.put(
        "/api/v1/healthcare/profile",
        headers=_auth_header(token_a),
        json={
            "age": 35,
            "blood_type": "O+",
            "allergies": ["Penicillin"],
            "chronic_conditions": ["Asthma"],
            "current_medications": ["Vitamin D3"],
            "medical_history_notes": "Synthetic test profile",
            "emergency_trigger_keyword": "BEACON NINE",
        },
    )
    assert prof.status_code == 200
    assert prof.json()["emergency_trigger_keyword"] == "BEACON NINE"

    # Upload medical report (.txt)
    sample_report = b"Lab Summary: Hemoglobin 13.8 g/dL, HbA1c 5.4%, LDL 95 mg/dL."
    upload = client.post(
        "/api/v1/records/upload",
        headers=_auth_header(token_a),
        data={"title": "Annual Lab Panel", "record_type": "lab_report"},
        files={"file": ("lab.txt", io.BytesIO(sample_report), "text/plain")},
    )
    assert upload.status_code == 201
    rec_id = upload.json()["record_id"]
    assert "HbA1c" in upload.json()["extracted_text"]
    assert len(upload.json()["terminology_explanations"]) >= 1

    # Register another user and verify ownership isolation
    other = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Other User",
            "email": "other@example.com",
            "password": "StrongPassword123!",
        },
    )
    token_b = other.json()["access_token"]
    dl_blocked = client.get(f"/api/v1/records/{rec_id}/download", headers=_auth_header(token_b))
    assert dl_blocked.status_code == 404


def test_doctors_and_appointment_workflow(client: TestClient):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "patient@careweave.ai", "password": "CareWeave123!"},
    )
    token = login.json()["access_token"]

    docs = client.get("/api/v1/doctors?specialty=Cardiology", headers=_auth_header(token))
    assert docs.status_code == 200
    assert len(docs.json()) >= 1
    doc_id = docs.json()[0]["doctor_id"]

    appt = client.post(
        "/api/v1/appointments",
        headers=_auth_header(token),
        json={
            "doctor_id": doc_id,
            "preferred_slot": "Mon 01:00 PM",
            "reason": "Routine heart wellness check",
            "consultation_type": "in_person",
            "share_health_summary_consent": True,
            "create_followup_reminder": True,
        },
    )
    assert appt.status_code == 201
    assert appt.json()["status"] == "pending"


def test_emergency_confirmation_and_consent(client: TestClient):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "patient@careweave.ai", "password": "CareWeave123!"},
    )
    token = login.json()["access_token"]

    # Unconfirmed SOS must be rejected
    rejected = client.post(
        "/api/v1/emergency/sos",
        headers=_auth_header(token),
        json={"user_confirmed": False, "location_consent": False},
    )
    assert rejected.status_code == 400

    # Confirmed SOS without location consent must strip coordinates
    confirmed = client.post(
        "/api/v1/emergency/sos",
        headers=_auth_header(token),
        json={
            "trigger_type": "one_tap_sos",
            "severity": "high",
            "description": "Need urgent assistance",
            "user_confirmed": True,
            "location_consent": False,
            "latitude": 37.77,
            "longitude": -122.41,
        },
    )
    assert confirmed.status_code == 201
    assert confirmed.json()["latitude"] is None
    assert confirmed.json()["status"] == "active"

    # Facilities endpoint
    facs = client.get("/api/v1/emergency/facilities?lat=37.7795&lon=-122.4193", headers=_auth_header(token))
    assert facs.status_code == 200
    assert facs.json()[0]["distance_km"] is not None


def test_public_reporting_and_admin_review(client: TestClient):
    p_login = client.post(
        "/api/v1/auth/login",
        json={"email": "patient@careweave.ai", "password": "CareWeave123!"},
    )
    p_token = p_login.json()["access_token"]

    rep = client.post(
        "/api/v1/reports",
        headers=_auth_header(p_token),
        data={
            "category": "sanitation",
            "facility_or_subject": "Sample Clinic Wing B",
            "description": "Restroom sanitation supplies were missing on Tuesday afternoon.",
            "user_confirmed": "true",
            "location_consent": "false",
        },
    )
    assert rep.status_code == 201
    report_id = rep.json()["report_id"]
    tracking_id = rep.json()["tracking_id"]

    # Track by ID
    tracked = client.get(f"/api/v1/reports/track/{tracking_id}", headers=_auth_header(p_token))
    assert tracked.status_code == 200
    assert tracked.json()["status"] == "submitted"

    # Admin updates status
    a_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@careweave.ai", "password": "AdminCare123!"},
    )
    a_token = a_login.json()["access_token"]
    reviewed = client.patch(
        f"/api/v1/reports/admin/{report_id}",
        headers=_auth_header(a_token),
        json={"status": "investigation_scheduled", "reviewer_notes": "Human reviewer assigned inspection."},
    )
    assert reviewed.status_code == 200
    assert reviewed.json()["status"] == "investigation_scheduled"


def test_langgraph_orchestrator_routing_and_confirmation(client: TestClient):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "patient@careweave.ai", "password": "CareWeave123!"},
    )
    token = login.json()["access_token"]

    # 1. Personal health query
    r1 = client.post(
        "/api/v1/orchestrator/chat",
        headers=_auth_header(token),
        json={"message": "What does HbA1c mean?"},
    )
    assert r1.status_code == 200
    assert r1.json()["routed_domain"] == "personal_healthcare"

    # 2. Custom trigger keyword ("BEACON NINE" set earlier) routes to emergency + requires confirmation
    r2 = client.post(
        "/api/v1/orchestrator/chat",
        headers=_auth_header(token),
        json={"message": "BEACON NINE please help me"},
    )
    assert r2.status_code == 200
    assert r2.json()["routed_domain"] == "emergency"
    assert r2.json()["requires_confirmation"] is True
    pending = r2.json()["pending_action"]
    assert pending["action_type"] == "trigger_sos"

    # 3. Doctor booking draft + confirmation execution
    r3 = client.post(
        "/api/v1/orchestrator/chat",
        headers=_auth_header(token),
        json={"message": "Please book an appointment with a cardiologist"},
    )
    assert r3.status_code == 200
    assert r3.json()["routed_domain"] == "doctor_coordination"
    assert r3.json()["requires_confirmation"] is True
    booking_pending = r3.json()["pending_action"]

    r3_confirm = client.post(
        "/api/v1/orchestrator/chat",
        headers=_auth_header(token),
        json={
            "message": "Confirm booking",
            "session_id": r3.json()["session_id"],
            "confirm_action": True,
            "pending_action": booking_pending,
        },
    )
    assert r3_confirm.status_code == 200
    assert r3_confirm.json()["requires_confirmation"] is False
    assert any("Created appointment" in act for act in r3_confirm.json()["actions_taken"])
