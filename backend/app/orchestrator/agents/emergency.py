"""Domain Agent 3: Emergency Assistance node with mandatory accidental-trigger protection."""

import uuid
from typing import Any, Dict, List

from app.orchestrator.state import OrchestratorState
from app.services.ai_service import EMERGENCY_PROTOTYPE_NOTICE


def run_emergency_agent(state: OrchestratorState) -> Dict[str, Any]:
    """Coordinates SOS confirmation, consent-gated location, and emergency contacts."""
    message = state.get("message", "")
    ctx = state.get("authorized_context", {})
    contacts: List[Dict[str, Any]] = ctx.get("emergency_contacts") or []
    profile = ctx.get("health_profile") or {}
    trigger_kw = profile.get("emergency_trigger_keyword", "CODE RED")

    location_consent = bool(state.get("location_consent", False))
    lat = state.get("latitude") if location_consent else None
    lon = state.get("longitude") if location_consent else None

    safety_notices = list(state.get("safety_notices", []))
    if EMERGENCY_PROTOTYPE_NOTICE not in safety_notices:
        safety_notices.append(EMERGENCY_PROTOTYPE_NOTICE)

    pending_action = {
        "action_id": f"act_{uuid.uuid4().hex[:10]}",
        "action_type": "trigger_sos",
        "domain": "emergency",
        "title": "Confirm Prototype Emergency SOS Request",
        "summary": (
            f"Create an active SOS request and notify {len(contacts)} configured emergency contact(s). "
            + ("Your consented coordinates will be attached." if location_consent and lat is not None else "Location will NOT be shared without consent.")
        ),
        "payload": {
            "trigger_type": "keyword_trigger" if trigger_kw.lower() in message.lower() else "ai_routed",
            "severity": "critical" if any(w in message.lower() for w in ["chest pain", "can't breathe", "unconscious", "bleeding", trigger_kw.lower()]) else "high",
            "description": message[:400],
            "location_consent": location_consent,
            "latitude": lat,
            "longitude": lon,
        },
    }

    contact_note = (
        f"You have **{len(contacts)}** emergency contact(s) ready to be notified."
        if contacts
        else "You have **0** emergency contacts saved yet — you can still create an SOS log and add contacts on the Emergency page."
    )

    response = (
        "**Emergency Coordination Activated (Confirmation Required)**\n\n"
        "To protect against accidental triggers, please **confirm** before I activate the prototype SOS workflow.\n"
        f"- {contact_note}\n"
        f"- Location sharing: **{'Consented & Ready' if location_consent else 'Disabled (requires explicit consent)'}**.\n\n"
        "If this is a real life-threatening medical emergency, please call **911** (or your local emergency number) immediately."
    )

    return {
        "requires_confirmation": True,
        "pending_action": pending_action,
        "suggested_route": "/emergency",
        "safety_notices": safety_notices,
        "response": response,
    }
