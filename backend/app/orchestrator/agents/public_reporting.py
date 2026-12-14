"""Domain Agent 4: Public Healthcare Reporting node with human-review safeguard."""

import uuid
from typing import Any, Dict

from app.orchestrator.state import OrchestratorState
from app.services.ai_service import PUBLIC_REPORT_NOTICE


def _infer_category(text: str) -> str:
    lower = text.lower()
    if any(w in lower for w in ["dirty", "sanit", "clean", "hygiene", "trash", "contamin"]):
        return "sanitation"
    if any(w in lower for w in ["wait", "delay", "queue", "hours", "slow"]):
        return "wait_times"
    if any(w in lower for w in ["bill", "overcharg", "fee", "invoice", "cost"]):
        return "billing_transparency"
    if any(w in lower for w in ["equipment", "machine", "broken", "scanner", "bed"]):
        return "equipment_shortage"
    if any(w in lower for w in ["wheelchair", "ramp", "access", "disab"]):
        return "accessibility"
    if any(w in lower for w in ["medicine", "drug", "stock", "pharmacy", "shortage"]):
        return "medication_availability"
    if any(w in lower for w in ["rude", "staff", "conduct", "behavior"]):
        return "staff_conduct"
    return "other"


def run_public_reporting_agent(state: OrchestratorState) -> Dict[str, Any]:
    """Drafts a public healthcare report and enforces human confirmation before submission."""
    message = state.get("message", "")
    lower = message.lower()
    ctx = state.get("authorized_context", {})
    reports = ctx.get("reports") or []

    safety_notices = list(state.get("safety_notices", []))
    if PUBLIC_REPORT_NOTICE not in safety_notices:
        safety_notices.append(PUBLIC_REPORT_NOTICE)

    # Check if the user is asking about existing report status
    if any(w in lower for w in ["status", "track", "my report", "cw-rpt"]):
        if not reports:
            return {
                "requires_confirmation": False,
                "suggested_route": "/reporting",
                "safety_notices": safety_notices,
                "response": "You have not submitted any public healthcare reports yet. You can file one in the **Public Reporting** module.",
            }
        lines = [
            f"- **{r['tracking_id']}** ({r['category'].replace('_', ' ').title()}) at *{r['facility_or_subject']}* — Status: **{r['status']}**"
            for r in reports[:5]
        ]
        return {
            "requires_confirmation": False,
            "suggested_route": "/reporting",
            "safety_notices": safety_notices,
            "response": "**Your Submitted Public Healthcare Reports:**\n" + "\n".join(lines),
        }

    category = _infer_category(message)
    location_consent = bool(state.get("location_consent", False))
    pending_action = {
        "action_id": f"act_{uuid.uuid4().hex[:10]}",
        "action_type": "submit_report",
        "domain": "public_reporting",
        "title": "Confirm Public Healthcare Report Submission",
        "summary": (
            f"Submit a public healthcare report under category '{category.replace('_', ' ')}' "
            "for authorized human administrator review."
        ),
        "payload": {
            "category": category,
            "facility_or_subject": "Reported Healthcare Facility (Review Pending)",
            "description": message[:2000],
            "location_consent": location_consent,
            "latitude": state.get("latitude") if location_consent else None,
            "longitude": state.get("longitude") if location_consent else None,
        },
    }

    return {
        "requires_confirmation": True,
        "pending_action": pending_action,
        "suggested_route": "/reporting",
        "safety_notices": safety_notices,
        "response": (
            f"I drafted a public healthcare report under category **{category.replace('_', ' ').title()}**.\n\n"
            "Before submitting, please **confirm** below. All submitted reports receive a tracking ID and "
            "are reviewed by an authorized human administrator before any action is taken."
        ),
    }
