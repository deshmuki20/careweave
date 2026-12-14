"""Logical table definitions shared across Supabase PostgreSQL, Local JSON, and AWS DynamoDB."""

from typing import Dict, Optional, Set

TABLE_SCHEMAS: Dict[str, Dict[str, Optional[str]]] = {
    "users": {"pk": "user_id", "sk": None},
    "health_profiles": {"pk": "user_id", "sk": None},
    "medical_records": {"pk": "user_id", "sk": "record_id"},
    "reminders": {"pk": "user_id", "sk": "reminder_id"},
    "doctors": {"pk": "doctor_id", "sk": None},
    "appointments": {"pk": "user_id", "sk": "appointment_id"},
    "emergency_requests": {"pk": "user_id", "sk": "request_id"},
    "emergency_contacts": {"pk": "user_id", "sk": "contact_id"},
    "healthcare_reports": {"pk": "report_id", "sk": None},
    "notifications": {"pk": "user_id", "sk": "notification_id"},
    "conversation_history": {"pk": "user_id", "sk": "message_id"},
    "audit_logs": {"pk": "user_id", "sk": "audit_id"},
}

JSONB_COLUMNS: Set[str] = {
    "allergies",
    "chronic_conditions",
    "current_medications",
    "terminology_explanations",
    "languages",
    "available_slots",
    "details",
}
