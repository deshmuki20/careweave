"""Central LangGraph AI Orchestrator request/response schemas."""

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


DomainIntent = Literal[
    "personal_healthcare",
    "doctor_coordination",
    "emergency",
    "public_reporting",
    "general",
]


class PendingConfirmationAction(BaseModel):
    action_id: str
    action_type: Literal["trigger_sos", "book_appointment", "submit_report", "create_reminder"]
    domain: DomainIntent
    title: str
    summary: str
    payload: Dict[str, Any] = Field(default_factory=dict)


class OrchestratorChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=3000)
    session_id: Optional[str] = Field(default=None, max_length=80)
    confirm_action: bool = False
    pending_action: Optional[PendingConfirmationAction] = None
    location_consent: bool = False
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)


class OrchestratorChatResponse(BaseModel):
    session_id: str
    message_id: str
    routed_domain: DomainIntent
    confidence: float
    response: str
    requires_confirmation: bool = False
    pending_action: Optional[PendingConfirmationAction] = None
    actions_taken: List[str] = Field(default_factory=list)
    context_used: List[str] = Field(default_factory=list)
    safety_notices: List[str] = Field(default_factory=list)
    suggested_route: Optional[str] = None
    created_at: str


class ConversationMessageResponse(BaseModel):
    message_id: str
    user_id: str
    session_id: str
    role: Literal["user", "assistant"]
    content: str
    routed_domain: Optional[str] = None
    created_at: str
