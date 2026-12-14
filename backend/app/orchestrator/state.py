"""Shared state definition for CareWeave AI's central LangGraph orchestrator."""

from typing import Any, Dict, List, Optional, TypedDict


class OrchestratorState(TypedDict, total=False):
    user_id: str
    user_role: str
    session_id: str
    message: str
    conversation_history: List[Dict[str, Any]]

    # Classification & Routing
    intent: str
    confidence: float
    suggested_route: Optional[str]

    # User-Authorized Context (scoped strictly to user_id)
    authorized_context: Dict[str, Any]
    context_used: List[str]

    # Human-in-the-loop Confirmation Gate
    requires_confirmation: bool
    confirm_action: bool
    pending_action: Optional[Dict[str, Any]]

    # Consent-gated Location
    location_consent: bool
    latitude: Optional[float]
    longitude: Optional[float]

    # Outputs
    module_result: Dict[str, Any]
    actions_taken: List[str]
    safety_notices: List[str]
    response: str
