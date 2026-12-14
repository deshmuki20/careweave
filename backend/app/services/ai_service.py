"""Groq LLM client service with safe local fallback when GROQ_API_KEY is unset."""

import json
import re
from typing import Any, Dict, List, Optional

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

MEDICAL_SAFETY_DISCLAIMER = (
    "Informational Notice: CareWeave AI provides general health information and coordination support only. "
    "It does not diagnose medical conditions or prescribe medications. Please consult a qualified healthcare professional for medical advice."
)

EMERGENCY_PROTOTYPE_NOTICE = (
    "Prototype Notice: This SOS workflow demonstrates CareWeave AI emergency coordination and contact notification. "
    "It does NOT automatically dispatch real ambulances or contact 911/112. In a life-threatening emergency, call your local emergency number immediately."
)

PUBLIC_REPORT_NOTICE = (
    "Human Review Notice: Public healthcare reports submitted here undergo review by authorized human administrators "
    "before any formal action is taken. CareWeave AI does not automatically accuse individuals or organizations."
)


class GroqAIService:
    """Thin wrapper over Groq LLM via LangChain with deterministic fallback for offline/keyless local dev."""

    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def is_live_groq_enabled(self) -> bool:
        return bool(self.settings.groq_api_key and self.settings.groq_api_key.strip())

    def _get_llm(self, temperature: float = 0.2) -> Optional[ChatGroq]:
        if not self.is_live_groq_enabled:
            return None
        return ChatGroq(
            api_key=self.settings.groq_api_key.strip(),
            model=self.settings.groq_model,
            temperature=temperature,
            max_retries=2,
        )

    def generate_text(self, system_prompt: str, user_prompt: str, fallback_text: str) -> str:
        llm = self._get_llm(temperature=0.25)
        if llm is None:
            return fallback_text
        try:
            resp = llm.invoke(
                [
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=user_prompt),
                ]
            )
            content = getattr(resp, "content", "")
            return content.strip() if isinstance(content, str) and content.strip() else fallback_text
        except Exception as exc:
            logger.warning("Groq text invocation failed; using fallback", extra={"extra_fields": {"error": str(exc)}})
            return fallback_text

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        fallback_dict: Dict[str, Any],
    ) -> Dict[str, Any]:
        llm = self._get_llm(temperature=0.0)
        if llm is None:
            return fallback_dict
        try:
            resp = llm.invoke(
                [
                    SystemMessage(content=system_prompt + "\nRespond strictly with valid JSON only."),
                    HumanMessage(content=user_prompt),
                ]
            )
            raw = str(getattr(resp, "content", "")).strip()
            match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
            if match:
                parsed = json.loads(match.group(0))
                if isinstance(parsed, dict):
                    return parsed
        except Exception as exc:
            logger.warning("Groq JSON invocation failed; using fallback", extra={"extra_fields": {"error": str(exc)}})
        return fallback_dict
