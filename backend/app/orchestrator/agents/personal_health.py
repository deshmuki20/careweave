"""Domain Agent 1: Personal Healthcare Assistant node."""

import re
import uuid
from typing import Any, Dict, List

from app.orchestrator.state import OrchestratorState
from app.services.ai_service import GroqAIService, MEDICAL_SAFETY_DISCLAIMER
from app.services.document_service import MedicalDocumentService


def run_personal_healthcare_agent(state: OrchestratorState) -> Dict[str, Any]:
    """Handles personal health profile Q&A, terminology explanation, and wellness reminders."""
    message = state.get("message", "")
    lower = message.lower()
    ctx = state.get("authorized_context", {})
    profile = ctx.get("health_profile") or {}
    records = ctx.get("medical_records") or []
    reminders = ctx.get("reminders") or []

    ai = GroqAIService()
    doc_service = MedicalDocumentService()
    actions_taken: List[str] = list(state.get("actions_taken", []))
    safety_notices = list(state.get("safety_notices", []))
    if MEDICAL_SAFETY_DISCLAIMER not in safety_notices:
        safety_notices.append(MEDICAL_SAFETY_DISCLAIMER)

    # Check if user wants to create a wellness reminder
    if any(kw in lower for kw in ["remind me", "add reminder", "create reminder", "wellness reminder", "medication reminder"]):
        cleaned_title = re.sub(r"(?i)(please\s+)?(remind me to|add a? ?reminder( to)?|create a? ?reminder( to)?)", "", message).strip(" .:")
        title = cleaned_title[:120] if cleaned_title else "Daily Wellness Check-in"
        pending_action = {
            "action_id": f"act_{uuid.uuid4().hex[:10]}",
            "action_type": "create_reminder",
            "domain": "personal_healthcare",
            "title": "Create Wellness Reminder",
            "summary": f"Save reminder '{title}' to your Personal Health Reminders.",
            "payload": {
                "title": title,
                "category": "medication" if "medic" in lower or "pill" in lower or "vitamin" in lower else "wellness",
                "schedule_time": "Daily (user configurable)",
                "notes": "Created via CareWeave AI Orchestrator",
            },
        }
        return {
            "requires_confirmation": True,
            "pending_action": pending_action,
            "suggested_route": "/profile",
            "safety_notices": safety_notices,
            "response": (
                f"I prepared a wellness reminder draft: **\"{title}\"**.\n\n"
                "Please confirm below if you would like me to save this reminder to your account."
            ),
        }

    # Check for medical term explanation
    glossary_hits = doc_service.find_glossary_terms(message)
    profile_summary_parts = []
    if profile:
        if profile.get("allergies"):
            profile_summary_parts.append(f"Allergies on file: {', '.join(profile['allergies'])}")
        if profile.get("chronic_conditions"):
            profile_summary_parts.append(f"Tracked conditions: {', '.join(profile['chronic_conditions'])}")
        if profile.get("current_medications"):
            profile_summary_parts.append(f"Listed medications/supplements: {', '.join(profile['current_medications'])}")
    if records:
        profile_summary_parts.append(f"Uploaded medical records: {len(records)} (latest: '{records[-1].get('title', 'Untitled')}')")
    if reminders:
        active_rem = [r for r in reminders if not r.get("completed")]
        profile_summary_parts.append(f"Active wellness reminders: {len(active_rem)}")

    context_block = "\n".join(profile_summary_parts) if profile_summary_parts else "No personal health profile details saved yet."

    fallback_parts = ["Here is an informational overview based on your CareWeave AI personal health workspace:"]
    if glossary_hits:
        fallback_parts.append("\n**Plain-Language Terminology:**")
        for hit in glossary_hits:
            fallback_parts.append(f"- **{hit.term}**: {hit.plain_explanation}")
    if profile_summary_parts:
        fallback_parts.append("\n**Your Authorized Health Context:**")
        for line in profile_summary_parts:
            fallback_parts.append(f"- {line}")
    else:
        fallback_parts.append(
            "\nYou haven't populated your Health Profile or uploaded medical reports yet. "
            "You can add allergies, medications, and upload reports in **Medical Records** or **Profile**."
        )
    fallback_parts.append(
        "\nIf you are experiencing new or worsening symptoms, please consult a licensed physician or schedule a consultation in **Doctor Discovery**."
    )
    fallback_response = "\n".join(fallback_parts)

    system_prompt = (
        "You are CareWeave AI's Personal Healthcare Assistant module. "
        "Help the user understand medical terms, summarize their own authorized profile/records, and suggest wellness tracking. "
        "STRICT RULES: Never diagnose any disease, never prescribe or adjust medication dosages, "
        "and clearly state that your response is informational only and a clinician should be consulted."
    )
    user_prompt = (
        f"User Question: {message}\n\n"
        f"User-Authorized Context:\n{context_block}\n\n"
        f"Matched Glossary Terms: {[h.model_dump() for h in glossary_hits]}"
    )
    response = ai.generate_text(system_prompt, user_prompt, fallback_response)

    return {
        "requires_confirmation": False,
        "suggested_route": "/records" if "record" in lower or "report" in lower or "lab" in lower else "/assistant",
        "actions_taken": actions_taken,
        "safety_notices": safety_notices,
        "response": response,
    }
