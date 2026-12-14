"""Synthetic sample data seeder for local development and prototype evaluation."""

from datetime import datetime, timezone
from typing import Dict, List

from app.adapters.factory import get_repository
from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.security import hash_password

logger = get_logger(__name__)

SAMPLE_DOCTORS: List[Dict] = [
    {
        "doctor_id": "doc_sample_01",
        "full_name": "Dr. Maya Lin, MD",
        "specialty": "Internal Medicine",
        "hospital_name": "CareWeave Sample General Hospital",
        "city": "Metroville",
        "latitude": 37.7795,
        "longitude": -122.4193,
        "years_experience": 12,
        "bio": "Sample physician profile focused on preventive primary care, chronic condition coordination, and lab literacy.",
        "languages": ["English", "Mandarin"],
        "available_slots": ["Mon 09:30 AM", "Tue 02:00 PM", "Thu 11:00 AM", "Fri 03:30 PM"],
        "rating": 4.9,
        "consultation_mode": "hybrid",
        "is_sample_data": True,
    },
    {
        "doctor_id": "doc_sample_02",
        "full_name": "Dr. Arjun Patel, MD",
        "specialty": "Cardiology",
        "hospital_name": "Harborview Sample Heart Institute",
        "city": "Metroville",
        "latitude": 37.7849,
        "longitude": -122.4094,
        "years_experience": 15,
        "bio": "Sample cardiology specialist focusing on blood pressure wellness, lipid management, and non-invasive diagnostics.",
        "languages": ["English", "Hindi", "Gujarati"],
        "available_slots": ["Mon 01:00 PM", "Wed 10:00 AM", "Fri 09:00 AM"],
        "rating": 4.8,
        "consultation_mode": "in_person",
        "is_sample_data": True,
    },
    {
        "doctor_id": "doc_sample_03",
        "full_name": "Dr. Elena Alvarez, MD",
        "specialty": "Pediatrics",
        "hospital_name": "Sunridge Sample Children's Clinic",
        "city": "Bayview",
        "latitude": 37.7685,
        "longitude": -122.4295,
        "years_experience": 9,
        "bio": "Sample pediatric care specialist supporting family wellness, routine checkups, and immunization scheduling.",
        "languages": ["English", "Spanish"],
        "available_slots": ["Tue 09:00 AM", "Wed 03:00 PM", "Thu 10:30 AM"],
        "rating": 4.9,
        "consultation_mode": "hybrid",
        "is_sample_data": True,
    },
    {
        "doctor_id": "doc_sample_04",
        "full_name": "Dr. Samuel Okafor, MD",
        "specialty": "Endocrinology",
        "hospital_name": "CareWeave Sample General Hospital",
        "city": "Metroville",
        "latitude": 37.7752,
        "longitude": -122.4351,
        "years_experience": 11,
        "bio": "Sample endocrinology specialist assisting with metabolic wellness, thyroid care, and diabetes education.",
        "languages": ["English"],
        "available_slots": ["Mon 11:30 AM", "Thu 02:30 PM", "Fri 01:00 PM"],
        "rating": 4.7,
        "consultation_mode": "telehealth",
        "is_sample_data": True,
    },
    {
        "doctor_id": "doc_sample_05",
        "full_name": "Dr. Hannah Brooks, MD",
        "specialty": "Pulmonology",
        "hospital_name": "Northgate Sample Medical Center",
        "city": "Northgate",
        "latitude": 37.7912,
        "longitude": -122.4018,
        "years_experience": 14,
        "bio": "Sample respiratory care specialist supporting asthma action plans, sleep wellness, and lung function reviews.",
        "languages": ["English", "French"],
        "available_slots": ["Tue 11:00 AM", "Wed 01:30 PM", "Fri 10:00 AM"],
        "rating": 4.8,
        "consultation_mode": "hybrid",
        "is_sample_data": True,
    },
    {
        "doctor_id": "doc_sample_06",
        "full_name": "Dr. Priya Nair, MD",
        "specialty": "Dermatology",
        "hospital_name": "Bayfront Sample Specialty Clinic",
        "city": "Bayview",
        "latitude": 37.7634,
        "longitude": -122.4121,
        "years_experience": 8,
        "bio": "Sample dermatology clinician offering skin health screenings and telehealth follow-ups.",
        "languages": ["English", "Malayalam"],
        "available_slots": ["Mon 03:00 PM", "Thu 09:30 AM"],
        "rating": 4.7,
        "consultation_mode": "telehealth",
        "is_sample_data": True,
    },
]

SAMPLE_EMERGENCY_FACILITIES: List[Dict] = [
    {
        "facility_id": "fac_sample_01",
        "name": "CareWeave Sample General Emergency Dept",
        "facility_type": "emergency_hospital",
        "address": "100 Sample Civic Plaza, Metroville",
        "phone": "(555) 010-9100 (Sample)",
        "latitude": 37.7795,
        "longitude": -122.4193,
        "open_24_7": True,
        "is_sample_data": True,
    },
    {
        "facility_id": "fac_sample_02",
        "name": "Harborview Sample Trauma & Heart Center",
        "facility_type": "trauma_center",
        "address": "420 Sample Harbor Blvd, Metroville",
        "phone": "(555) 010-9110 (Sample)",
        "latitude": 37.7862,
        "longitude": -122.4065,
        "open_24_7": True,
        "is_sample_data": True,
    },
    {
        "facility_id": "fac_sample_03",
        "name": "Sunridge Sample 24h Urgent Care",
        "facility_type": "urgent_care",
        "address": "88 Sample Oak Ave, Bayview",
        "phone": "(555) 010-9122 (Sample)",
        "latitude": 37.7685,
        "longitude": -122.4295,
        "open_24_7": True,
        "is_sample_data": True,
    },
    {
        "facility_id": "fac_sample_04",
        "name": "Northgate Sample Acute Care Clinic",
        "facility_type": "urgent_care",
        "address": "515 Sample Pine St, Northgate",
        "phone": "(555) 010-9140 (Sample)",
        "latitude": 37.7912,
        "longitude": -122.4018,
        "open_24_7": False,
        "is_sample_data": True,
    },
]


def seed_initial_data() -> None:
    """Idempotently populate synthetic sample doctors, demo users, and starter workflows."""
    now = datetime.now(timezone.utc).isoformat()

    doctors_repo = get_repository("doctors")
    if not doctors_repo.scan_all():
        for doc in SAMPLE_DOCTORS:
            doctors_repo.put_item(doc)
        logger.info("Seeded sample doctors directory", extra={"extra_fields": {"count": len(SAMPLE_DOCTORS)}})

    settings = get_settings()
    if settings.effective_auth_provider != "local":
        logger.info("Non-local auth provider active; skipping local demo user password seeding.")
        return

    users_repo = get_repository("users")
    existing_users = users_repo.scan_all()
    emails = {u.get("email", "").lower() for u in existing_users}

    demo_patient_id = "usr_demo_patient_01"
    if "patient@careweave.ai" not in emails:
        users_repo.put_item(
            {
                "user_id": demo_patient_id,
                "full_name": "Alex Rivera (Demo Patient)",
                "email": "patient@careweave.ai",
                "password_hash": hash_password("CareWeave123!"),
                "role": "patient",
                "phone": "+1-555-0199",
                "created_at": now,
            }
        )

        get_repository("health_profiles").put_item(
            {
                "user_id": demo_patient_id,
                "age": 34,
                "blood_type": "O+",
                "allergies": ["Penicillin"],
                "chronic_conditions": ["Mild seasonal asthma"],
                "current_medications": ["Vitamin D3 1000 IU (daily supplement)"],
                "medical_history_notes": "Synthetic demo profile. Annual checkups up to date.",
                "emergency_trigger_keyword": "CODE RED",
                "updated_at": now,
            }
        )

        get_repository("reminders").put_item(
            {
                "user_id": demo_patient_id,
                "reminder_id": "rem_demo_01",
                "title": "Evening Hydration & Inhaler Check",
                "category": "wellness",
                "schedule_time": "Daily at 08:00 PM",
                "notes": "Synthetic sample wellness reminder.",
                "completed": False,
                "created_at": now,
            }
        )
        get_repository("reminders").put_item(
            {
                "user_id": demo_patient_id,
                "reminder_id": "rem_demo_02",
                "title": "Annual Lipid Panel Follow-up",
                "category": "checkup",
                "schedule_time": "Next Tuesday 10:00 AM",
                "notes": "Bring latest lab summary to sample consultation.",
                "completed": False,
                "created_at": now,
            }
        )

        get_repository("emergency_contacts").put_item(
            {
                "user_id": demo_patient_id,
                "contact_id": "ec_demo_01",
                "name": "Jordan Rivera (Sample Contact)",
                "relationship": "Sibling",
                "phone": "+1-555-0144",
                "notify_on_sos": True,
                "created_at": now,
            }
        )

        get_repository("appointments").put_item(
            {
                "user_id": demo_patient_id,
                "appointment_id": "apt_demo_01",
                "doctor_id": "doc_sample_01",
                "doctor_name": "Dr. Maya Lin, MD",
                "specialty": "Internal Medicine",
                "hospital_name": "CareWeave Sample General Hospital",
                "preferred_slot": "Thu 11:00 AM",
                "reason": "Annual preventive wellness checkup and lab review (sample)",
                "consultation_type": "in_person",
                "share_health_summary_consent": True,
                "status": "confirmed",
                "notes": "Sample appointment pre-seeded for demo exploration.",
                "is_sample_data": True,
                "created_at": now,
                "updated_at": now,
            }
        )

        get_repository("healthcare_reports").put_item(
            {
                "report_id": "rpt_demo_01",
                "tracking_id": "CW-RPT-1001",
                "user_id": demo_patient_id,
                "category": "wait_times",
                "facility_or_subject": "Metroville Sample Outpatient Clinic",
                "description": "Synthetic sample report: Extended outpatient check-in queue delays reported during Monday morning hours.",
                "location_consent": True,
                "location_text": "Metroville Central District",
                "latitude": 37.7795,
                "longitude": -122.4193,
                "evidence_file_name": None,
                "evidence_storage_key": None,
                "status": "under_review",
                "reviewer_notes": "Assigned to human operations reviewer for verification.",
                "reviewed_by": "usr_demo_admin_01",
                "human_review_notice": "Reports undergo authorized human review before any action is taken.",
                "created_at": now,
                "updated_at": now,
            }
        )

        get_repository("notifications").put_item(
            {
                "user_id": demo_patient_id,
                "notification_id": "notif_demo_01",
                "channel": "local_in_app",
                "title": "Welcome to CareWeave AI",
                "message": "Your connected healthcare ecosystem is ready. Explore AI orchestration, records, doctors, SOS safety, and public reporting.",
                "domain": "general",
                "is_read": False,
                "created_at": now,
            }
        )

    if "admin@careweave.ai" not in emails:
        users_repo.put_item(
            {
                "user_id": "usr_demo_admin_01",
                "full_name": "Dr. Taylor Morgan (Sample Admin Reviewer)",
                "email": "admin@careweave.ai",
                "password_hash": hash_password("AdminCare123!"),
                "role": "admin",
                "phone": "+1-555-0188",
                "created_at": now,
            }
        )
