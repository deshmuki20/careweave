"""Central LangGraph AI Orchestrator connecting all four CareWeave AI domains."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List

from langgraph.graph import END, START, StateGraph

from app.adapters.cloudwatch_adapter import AuditAndMonitoringAdapter
from app.adapters.dynamodb_adapter import get_repository
from app.adapters.sns_adapter import NotificationAdapter
from app.core.security import sanitize_text
from app.orchestrator.agents.doctor_coordination import run_doctor_coordination_agent
from app.orchestrator.agents.emergency import run_emergency_agent
from app.orchestrator.agents.personal_health import run_personal_healthcare_agent
from app.orchestrator.agents.public_reporting import run_public_reporting_agent
from app.orchestrator.state import OrchestratorState
from app.services.ai_service import (
    EMERGENCY_PROTOTYPE_NOTICE,
    GroqAIService,
    MEDICAL_SAFETY_DISCLAIMER,
    PUBLIC_REPORT_NOTICE,
)


def _deterministic_classify(message: str, trigger_keyword: str) -> tuple[str, float]:
    lower = message.lower()
    if trigger_keyword and trigger_keyword.lower() in lower:
        return "emergency", 0.99

    emergency_kw = ["sos", "emergency", "urgent help", "chest pain", "can't breathe", "unconscious", "bleeding", "ambulance", "911"]
    doctor_kw = ["doctor", "specialist", "hospital", "appointment", "book", "schedule", "cardiolog", "pediatric", "dermatolog", "endocrin", "pulmonolog", "physician", "clinic"]
    report_kw = ["complaint", "report", "sanitation", "wait time", "billing", "overcharge", "equipment", "shortage", "track report", "cw-rpt", "public health"]
    health_kw = ["health", "symptom", "medication", "allergy", "allergies", "lab", "record", "report summary", "what does", "explain", "hemoglobin", "a1c", "cholesterol", "remind", "wellness", "blood pressure"]

    scores = {
        "emergency": sum(2 for k in emergency_kw if k in lower),
        "doctor_coordination": sum(1 for k in doctor_kw if k in lower),
        "public_reporting": sum(1 for k in report_kw if k in lower),
        "personal_healthcare": sum(1 for k in health_kw if k in lower),
    }
    best_domain = max(scores, key=scores.get)  # type: ignore[arg-type]
    best_score = scores[best_domain]
    if best_score == 0:
        return "general", 0.65
    confidence = min(0.95, 0.72 + best_score * 0.06)
    return best_domain, round(confidence, 2)


def classify_intent_node(state: OrchestratorState) -> Dict[str, Any]:
    """Step 1 & 2 & 3: Understand user intent and classify into one of the four domains or general."""
    # If user is confirming an already-prepared sensitive action, preserve its domain
    if state.get("confirm_action") and state.get("pending_action"):
        pa = state["pending_action"]
        return {
            "intent": pa.get("domain", "general"),
            "confidence": 1.0,
        }

    user_id = state["user_id"]
    profile = get_repository("health_profiles").get_item(user_id) or {}
    trigger_kw = profile.get("emergency_trigger_keyword", "CODE RED")
    message = state.get("message", "")

    fallback_intent, fallback_conf = _deterministic_classify(message, trigger_kw)

    # Trigger keyword always overrides immediately for safety
    if trigger_kw and trigger_kw.lower() in message.lower():
        return {"intent": "emergency", "confidence": 0.99}

    ai = GroqAIService()
    if ai.is_live_groq_enabled:
        classified = ai.generate_json(
            (
                "Classify the healthcare platform user request into exactly one domain: "
                "'personal_healthcare', 'doctor_coordination', 'emergency', 'public_reporting', or 'general'. "
                "Return JSON: {\"intent\": \"...\", \"confidence\": 0.0-1.0}."
            ),
            f"User Message: {message}",
            {"intent": fallback_intent, "confidence": fallback_conf},
        )
        intent = classified.get("intent", fallback_intent)
        if intent not in {"personal_healthcare", "doctor_coordination", "emergency", "public_reporting", "general"}:
            intent = fallback_intent
        try:
            conf = float(classified.get("confidence", fallback_conf))
        except (TypeError, ValueError):
            conf = fallback_conf
        return {"intent": intent, "confidence": conf}

    return {"intent": fallback_intent, "confidence": fallback_conf}


def retrieve_context_node(state: OrchestratorState) -> Dict[str, Any]:
    """Step 5: Retrieve ONLY user-authorized context scoped strictly to state['user_id']."""
    user_id = state["user_id"]
    intent = state.get("intent", "general")
    context: Dict[str, Any] = {}
    context_used: List[str] = []

    profile = get_repository("health_profiles").get_item(user_id)
    if profile:
        context["health_profile"] = profile
        context_used.append("HealthProfile")

    if intent in {"personal_healthcare", "general"}:
        records = get_repository("medical_records").query_by_pk(user_id)
        reminders = get_repository("reminders").query_by_pk(user_id)
        context["medical_records"] = records
        context["reminders"] = reminders
        if records:
            context_used.append(f"MedicalRecords({len(records)})")
        if reminders:
            context_used.append(f"Reminders({len(reminders)})")

    if intent in {"doctor_coordination", "general"}:
        doctors = get_repository("doctors").scan_all()
        appointments = get_repository("appointments").query_by_pk(user_id)
        context["doctors"] = doctors
        context["appointments"] = appointments
        context_used.append(f"SampleDoctorsDirectory({len(doctors)})")
        if appointments:
            context_used.append(f"Appointments({len(appointments)})")

    if intent == "emergency":
        contacts = get_repository("emergency_contacts").query_by_pk(user_id)
        context["emergency_contacts"] = contacts
        context_used.append(f"EmergencyContacts({len(contacts)})")

    if intent == "public_reporting":
        all_reports = get_repository("healthcare_reports").scan_all()
        user_reports = [r for r in all_reports if r.get("user_id") == user_id]
        context["reports"] = user_reports
        if user_reports:
            context_used.append(f"HealthcareReports({len(user_reports)})")

    return {"authorized_context": context, "context_used": context_used}


def run_general_coordinator_node(state: OrchestratorState) -> Dict[str, Any]:
    """Handles cross-domain or introductory queries across CareWeave AI."""
    ctx = state.get("authorized_context", {})
    appts = len(ctx.get("appointments") or [])
    recs = len(ctx.get("medical_records") or [])
    rems = len([r for r in (ctx.get("reminders") or []) if not r.get("completed")])
    ai = GroqAIService()

    fallback = (
        "Welcome to **CareWeave AI**. I coordinate all four healthcare domains in one place:\n"
        "1. **Personal Healthcare**: Explain medical terms, review your health profile/records, or set wellness reminders.\n"
        "2. **Doctor Coordination**: Search sample specialists and request appointments.\n"
        "3. **Emergency Assistance**: Trigger confirmed prototype SOS alerts and view nearby emergency facilities.\n"
        "4. **Public Healthcare Reporting**: File healthcare facility complaints for human review.\n\n"
        f"Currently in your workspace: **{recs}** medical record(s), **{appts}** appointment(s), and **{rems}** active reminder(s). "
        "How can I coordinate your care today?"
    )
    response = ai.generate_text(
        (
            "You are CareWeave AI's central coordinator. Briefly explain how you connect Personal Healthcare, "
            "Doctor Coordination, Emergency Assistance, and Public Healthcare Reporting, and offer next steps."
        ),
        state.get("message", ""),
        fallback,
    )
    return {
        "requires_confirmation": False,
        "suggested_route": "/dashboard",
        "safety_notices": [MEDICAL_SAFETY_DISCLAIMER],
        "response": response,
    }


def execute_confirmed_action_node(state: OrchestratorState) -> Dict[str, Any]:
    """Step 6 & 7: Executes sensitive actions ONLY after explicit human confirmation."""
    pa = state.get("pending_action") or {}
    action_type = pa.get("action_type")
    payload = pa.get("payload") or {}
    user_id = state["user_id"]
    user_role = state.get("user_role", "patient")
    now = datetime.now(timezone.utc).isoformat()

    notifier = NotificationAdapter()
    auditor = AuditAndMonitoringAdapter()
    actions_taken: List[str] = []
    safety_notices: List[str] = []

    if action_type == "trigger_sos":
        contacts = get_repository("emergency_contacts").query_by_pk(user_id)
        notify_contacts = [c for c in contacts if c.get("notify_on_sos", True)]
        loc_consent = bool(payload.get("location_consent") or state.get("location_consent"))
        req_id = f"sos_{uuid.uuid4().hex[:10]}"
        item = {
            "user_id": user_id,
            "request_id": req_id,
            "trigger_type": payload.get("trigger_type", "ai_routed"),
            "severity": payload.get("severity", "high"),
            "description": sanitize_text(str(payload.get("description", "Confirmed SOS via AI Orchestrator"))),
            "user_confirmed": True,
            "location_consent": loc_consent,
            "latitude": payload.get("latitude") if loc_consent else None,
            "longitude": payload.get("longitude") if loc_consent else None,
            "location_label": "Consented Coordinates" if loc_consent else None,
            "status": "active",
            "contacts_notified_count": len(notify_contacts),
            "prototype_notice": EMERGENCY_PROTOTYPE_NOTICE,
            "created_at": now,
            "updated_at": now,
        }
        get_repository("emergency_requests").put_item(item)
        notifier.send_notification(
            user_id=user_id,
            title="Prototype SOS Activated",
            message=f"SOS request {req_id} is active. {len(notify_contacts)} contact(s) logged for alert.",
            domain="emergency",
            is_emergency=True,
        )
        auditor.record_audit(user_id, user_role, "emergency_sos_confirmed", "EmergencyRequest", req_id, {"contacts_notified": len(notify_contacts)})
        actions_taken.append(f"Created SOS request {req_id}")
        safety_notices.append(EMERGENCY_PROTOTYPE_NOTICE)
        return {
            "requires_confirmation": False,
            "pending_action": None,
            "actions_taken": actions_taken,
            "safety_notices": safety_notices,
            "suggested_route": "/emergency",
            "response": (
                f"**Prototype SOS Request Activated (`{req_id}`)**\n\n"
                f"- Emergency contacts notified (prototype simulation / SNS): **{len(notify_contacts)}**\n"
                f"- Location shared: **{'Yes (with consent)' if loc_consent else 'No'}**\n\n"
                "You can track or cancel this request anytime on the **Emergency Assistance** page."
            ),
        }

    if action_type == "book_appointment":
        doc = get_repository("doctors").get_item(str(payload.get("doctor_id", "")))
        if not doc:
            return {
                "requires_confirmation": False,
                "pending_action": None,
                "response": "Selected sample doctor was not found. Please browse Doctor Discovery.",
            }
        appt_id = f"apt_{uuid.uuid4().hex[:10]}"
        slot = sanitize_text(str(payload.get("preferred_slot", "Next Available Slot")), 80)
        appt = {
            "user_id": user_id,
            "appointment_id": appt_id,
            "doctor_id": doc["doctor_id"],
            "doctor_name": doc["full_name"],
            "specialty": doc["specialty"],
            "hospital_name": doc["hospital_name"],
            "preferred_slot": slot,
            "reason": sanitize_text(str(payload.get("reason", "Consultation request")), 800),
            "consultation_type": payload.get("consultation_type", "in_person"),
            "share_health_summary_consent": bool(payload.get("share_health_summary_consent", False)),
            "status": "pending",
            "notes": "Requested via CareWeave AI Orchestrator",
            "is_sample_data": True,
            "created_at": now,
            "updated_at": now,
        }
        get_repository("appointments").put_item(appt)
        if payload.get("create_followup_reminder", True):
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
            actions_taken.append("Created appointment follow-up reminder")
        notifier.send_notification(
            user_id=user_id,
            title="Appointment Request Submitted",
            message=f"Sample request {appt_id} with {doc['full_name']} ({slot}) is pending.",
            domain="doctor_coordination",
        )
        auditor.record_audit(user_id, user_role, "appointment_booked", "Appointment", appt_id, {"doctor_id": doc["doctor_id"]})
        actions_taken.append(f"Created appointment {appt_id}")
        return {
            "requires_confirmation": False,
            "pending_action": None,
            "actions_taken": actions_taken,
            "suggested_route": "/appointments",
            "response": (
                f"**Sample Appointment Requested (`{appt_id}`)**\n\n"
                f"- Specialist: **{doc['full_name']}** ({doc['specialty']})\n"
                f"- Slot: **{slot}**\n"
                "- Status: **Pending** (follow-up reminder added)\n\n"
                "Manage or track your booking on the **Appointments** page."
            ),
        }

    if action_type == "submit_report":
        report_id = f"rpt_{uuid.uuid4().hex[:10]}"
        tracking_id = f"CW-RPT-{uuid.uuid4().hex[:4].upper()}"
        loc_consent = bool(payload.get("location_consent") or state.get("location_consent"))
        report = {
            "report_id": report_id,
            "tracking_id": tracking_id,
            "user_id": user_id,
            "category": payload.get("category", "other"),
            "facility_or_subject": sanitize_text(str(payload.get("facility_or_subject", "Healthcare Facility")), 200),
            "description": sanitize_text(str(payload.get("description", "")), 2500),
            "location_consent": loc_consent,
            "location_text": "Consented via Orchestrator" if loc_consent else None,
            "latitude": payload.get("latitude") if loc_consent else None,
            "longitude": payload.get("longitude") if loc_consent else None,
            "evidence_file_name": None,
            "evidence_storage_key": None,
            "status": "submitted",
            "reviewer_notes": None,
            "reviewed_by": None,
            "human_review_notice": PUBLIC_REPORT_NOTICE,
            "created_at": now,
            "updated_at": now,
        }
        get_repository("healthcare_reports").put_item(report)
        notifier.send_notification(
            user_id=user_id,
            title="Public Healthcare Report Submitted",
            message=f"Tracking ID {tracking_id} created and queued for authorized human review.",
            domain="public_reporting",
        )
        auditor.record_audit(user_id, user_role, "public_report_submitted", "HealthcareReport", report_id, {"tracking_id": tracking_id})
        actions_taken.append(f"Submitted report {tracking_id}")
        safety_notices.append(PUBLIC_REPORT_NOTICE)
        return {
            "requires_confirmation": False,
            "pending_action": None,
            "actions_taken": actions_taken,
            "safety_notices": safety_notices,
            "suggested_route": "/reporting",
            "response": (
                f"**Public Healthcare Report Submitted**\n\n"
                f"- Tracking ID: **{tracking_id}**\n"
                "- Status: **Submitted (Queued for Authorized Human Review)**\n\n"
                "You can attach evidence or monitor status updates on the **Public Reporting** page."
            ),
        }

    if action_type == "create_reminder":
        rem_id = f"rem_{uuid.uuid4().hex[:10]}"
        title = sanitize_text(str(payload.get("title", "Daily Wellness Reminder")), 150)
        rem = {
            "user_id": user_id,
            "reminder_id": rem_id,
            "title": title,
            "category": payload.get("category", "wellness"),
            "schedule_time": sanitize_text(str(payload.get("schedule_time", "Daily")), 80),
            "notes": sanitize_text(str(payload.get("notes", "")), 400),
            "completed": False,
            "created_at": now,
        }
        get_repository("reminders").put_item(rem)
        auditor.record_audit(user_id, user_role, "reminder_created", "Reminder", rem_id, {})
        actions_taken.append(f"Created reminder {rem_id}")
        return {
            "requires_confirmation": False,
            "pending_action": None,
            "actions_taken": actions_taken,
            "safety_notices": [MEDICAL_SAFETY_DISCLAIMER],
            "suggested_route": "/profile",
            "response": f"Saved your wellness reminder: **\"{title}\"** (`{rem_id}`). You can manage reminders in **Profile** or **Dashboard**.",
        }

    return {"requires_confirmation": False, "pending_action": None, "response": "No pending action was recognized."}


def unified_response_node(state: OrchestratorState) -> Dict[str, Any]:
    """Step 8: Persist conversation turns and emit CloudWatch monitoring telemetry."""
    user_id = state["user_id"]
    session_id = state["session_id"]
    now = datetime.now(timezone.utc).isoformat()
    conv_repo = get_repository("conversation_history")

    user_msg_id = f"msg_{uuid.uuid4().hex[:12]}"
    assistant_msg_id = f"msg_{uuid.uuid4().hex[:12]}"

    conv_repo.put_item(
        {
            "user_id": user_id,
            "message_id": user_msg_id,
            "session_id": session_id,
            "role": "user",
            "content": state.get("message", ""),
            "routed_domain": state.get("intent", "general"),
            "created_at": now,
        }
    )
    conv_repo.put_item(
        {
            "user_id": user_id,
            "message_id": assistant_msg_id,
            "session_id": session_id,
            "role": "assistant",
            "content": state.get("response", ""),
            "routed_domain": state.get("intent", "general"),
            "created_at": now,
        }
    )

    AuditAndMonitoringAdapter().emit_metric("OrchestratorTurn", 1.0)
    return {"module_result": {"assistant_message_id": assistant_msg_id}}


def _route_after_context(state: OrchestratorState) -> str:
    if state.get("confirm_action") and state.get("pending_action"):
        return "execute_confirmed_action"
    intent = state.get("intent", "general")
    if intent in {"personal_healthcare", "doctor_coordination", "emergency", "public_reporting"}:
        return intent
    return "general"


def build_orchestrator_graph():
    """Compile the central CareWeave AI LangGraph workflow."""
    graph = StateGraph(OrchestratorState)

    graph.add_node("classify_intent", classify_intent_node)
    graph.add_node("retrieve_context", retrieve_context_node)
    graph.add_node("personal_healthcare", run_personal_healthcare_agent)
    graph.add_node("doctor_coordination", run_doctor_coordination_agent)
    graph.add_node("emergency", run_emergency_agent)
    graph.add_node("public_reporting", run_public_reporting_agent)
    graph.add_node("general", run_general_coordinator_node)
    graph.add_node("execute_confirmed_action", execute_confirmed_action_node)
    graph.add_node("unified_response", unified_response_node)

    graph.add_edge(START, "classify_intent")
    graph.add_edge("classify_intent", "retrieve_context")
    graph.add_conditional_edges(
        "retrieve_context",
        _route_after_context,
        {
            "personal_healthcare": "personal_healthcare",
            "doctor_coordination": "doctor_coordination",
            "emergency": "emergency",
            "public_reporting": "public_reporting",
            "general": "general",
            "execute_confirmed_action": "execute_confirmed_action",
        },
    )

    for node in [
        "personal_healthcare",
        "doctor_coordination",
        "emergency",
        "public_reporting",
        "general",
        "execute_confirmed_action",
    ]:
        graph.add_edge(node, "unified_response")

    graph.add_edge("unified_response", END)
    return graph.compile()


careweave_orchestrator = build_orchestrator_graph()
