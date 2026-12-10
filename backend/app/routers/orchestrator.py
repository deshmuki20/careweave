"""Central LangGraph AI Orchestrator router."""

import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, Query

from app.adapters.dynamodb_adapter import get_repository
from app.core.security import get_current_user, sanitize_text
from app.orchestrator.graph import careweave_orchestrator
from app.schemas.orchestrator import (
    ConversationMessageResponse,
    OrchestratorChatRequest,
    OrchestratorChatResponse,
    PendingConfirmationAction,
)

router = APIRouter(prefix="/orchestrator", tags=["AI Orchestrator"])


@router.post("/chat", response_model=OrchestratorChatResponse)
def chat_with_orchestrator(payload: OrchestratorChatRequest, current_user: dict = Depends(get_current_user)):
    user_id = current_user["user_id"]
    session_id = payload.session_id or f"sess_{uuid.uuid4().hex[:10]}"
    clean_message = sanitize_text(payload.message, 3000)

    history = [
        m
        for m in get_repository("conversation_history").query_by_pk(user_id)
        if m.get("session_id") == session_id
    ]
    history.sort(key=lambda m: m.get("created_at", ""))

    initial_state = {
        "user_id": user_id,
        "user_role": current_user.get("role", "patient"),
        "session_id": session_id,
        "message": clean_message,
        "conversation_history": history[-10:],
        "confirm_action": payload.confirm_action,
        "pending_action": payload.pending_action.model_dump() if payload.pending_action else None,
        "location_consent": payload.location_consent,
        "latitude": payload.latitude if payload.location_consent else None,
        "longitude": payload.longitude if payload.location_consent else None,
        "actions_taken": [],
        "safety_notices": [],
    }

    result = careweave_orchestrator.invoke(initial_state)

    pa_raw = result.get("pending_action")
    pending_model = PendingConfirmationAction(**pa_raw) if isinstance(pa_raw, dict) and result.get("requires_confirmation") else None
    msg_id = (result.get("module_result") or {}).get("assistant_message_id", f"msg_{uuid.uuid4().hex[:10]}")

    return OrchestratorChatResponse(
        session_id=session_id,
        message_id=msg_id,
        routed_domain=result.get("intent", "general"),
        confidence=float(result.get("confidence", 0.8)),
        response=result.get("response", ""),
        requires_confirmation=bool(result.get("requires_confirmation", False)),
        pending_action=pending_model,
        actions_taken=result.get("actions_taken", []),
        context_used=result.get("context_used", []),
        safety_notices=result.get("safety_notices", []),
        suggested_route=result.get("suggested_route"),
        created_at=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/history", response_model=List[ConversationMessageResponse])
def get_conversation_history(
    session_id: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
):
    items = get_repository("conversation_history").query_by_pk(current_user["user_id"])
    if session_id:
        items = [m for m in items if m.get("session_id") == session_id]
    items.sort(key=lambda m: m.get("created_at", ""))
    return [ConversationMessageResponse(**m) for m in items[-50:]]
