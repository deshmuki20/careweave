"""Domain Agent 2: Doctor and Hospital Coordination node."""

import uuid
from typing import Any, Dict, List

from app.orchestrator.state import OrchestratorState
from app.services.ai_service import GroqAIService


def run_doctor_coordination_agent(state: OrchestratorState) -> Dict[str, Any]:
    """Matches sample specialists, reviews appointments, and prepares confirmed booking requests."""
    message = state.get("message", "")
    lower = message.lower()
    ctx = state.get("authorized_context", {})
    doctors: List[Dict[str, Any]] = ctx.get("doctors") or []
    appointments: List[Dict[str, Any]] = ctx.get("appointments") or []
    ai = GroqAIService()

    # Filter sample doctors matching query terms
    matched_doctors = []
    for doc in doctors:
        haystack = f"{doc.get('full_name', '')} {doc.get('specialty', '')} {doc.get('hospital_name', '')} {doc.get('bio', '')}".lower()
        tokens = [t for t in lower.replace(",", " ").split() if len(t) > 3]
        score = sum(1 for t in tokens if t in haystack)
        if score > 0:
            matched_doctors.append((score, doc))
    matched_doctors.sort(key=lambda x: x[0], reverse=True)
    top_doctors = [d for _, d in matched_doctors[:3]] or doctors[:3]

    # Check if user wants to book an appointment right away
    booking_intent = any(kw in lower for kw in ["book", "schedule", "request appointment", "make an appointment", "reserve slot"])
    if booking_intent and top_doctors:
        chosen = top_doctors[0]
        chosen_slot = (chosen.get("available_slots") or ["Next Available Slot"])[0]
        pending_action = {
            "action_id": f"act_{uuid.uuid4().hex[:10]}",
            "action_type": "book_appointment",
            "domain": "doctor_coordination",
            "title": f"Request Sample Appointment with {chosen['full_name']}",
            "summary": (
                f"Book a sample appointment request with {chosen['full_name']} ({chosen['specialty']}) "
                f"at {chosen['hospital_name']} for {chosen_slot}."
            ),
            "payload": {
                "doctor_id": chosen["doctor_id"],
                "preferred_slot": chosen_slot,
                "reason": message[:300],
                "consultation_type": "telehealth" if chosen.get("consultation_mode") == "telehealth" else "in_person",
                "share_health_summary_consent": False,
                "create_followup_reminder": True,
            },
        }
        return {
            "requires_confirmation": True,
            "pending_action": pending_action,
            "suggested_route": f"/doctors/{chosen['doctor_id']}",
            "safety_notices": list(state.get("safety_notices", []))
            + ["Sample Directory Notice: Listed doctors and hospitals are synthetic sample entries for prototype demonstration."],
            "response": (
                f"I found **{chosen['full_name']}** ({chosen['specialty']} at {chosen['hospital_name']}), "
                f"with an open sample slot on **{chosen_slot}**.\n\n"
                "Please confirm below to submit this appointment request (and create a follow-up reminder), "
                "or visit **Doctor Discovery** to browse all specialists."
            ),
        }

    # Otherwise provide coordinated guidance on doctors & existing appointments
    doc_lines = [
        f"- **{d['full_name']}** — {d['specialty']} at {d['hospital_name']} (Slots: {', '.join(d.get('available_slots', [])[:2])})"
        for d in top_doctors
    ]
    appt_lines = [
        f"- {a['doctor_name']} ({a['preferred_slot']}) — Status: **{a['status']}**"
        for a in appointments[:3]
    ]
    fallback = (
        "Here are matching **sample specialists** in the CareWeave AI directory:\n"
        + "\n".join(doc_lines)
        + ("\n\n**Your Current Appointments:**\n" + "\n".join(appt_lines) if appt_lines else "\n\nYou have no appointments scheduled yet.")
        + "\n\nSay *'book appointment with [specialty/doctor]'* or open **Doctor Discovery** to request a slot."
    )
    system_prompt = (
        "You are CareWeave AI's Doctor & Hospital Coordination module. "
        "Recommend matching sample doctors from the provided list and summarize the user's appointment status. "
        "Clarify that listed doctors/hospitals are sample data in this prototype."
    )
    user_prompt = f"User Request: {message}\nTop Sample Doctors: {top_doctors}\nUser Appointments: {appointments}"
    response = ai.generate_text(system_prompt, user_prompt, fallback)

    return {
        "requires_confirmation": False,
        "suggested_route": "/doctors",
        "safety_notices": list(state.get("safety_notices", []))
        + ["Sample Directory Notice: Doctors and hospitals shown are synthetic prototype entries."],
        "response": response,
    }
