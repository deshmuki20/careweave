"""Medical document extraction, summarization, and plain-language terminology explanation."""

import io
from pathlib import Path
from typing import Dict, List, Tuple

from pypdf import PdfReader

from app.core.logging import get_logger
from app.schemas.healthcare import MedicalTermExplanation
from app.services.ai_service import GroqAIService, MEDICAL_SAFETY_DISCLAIMER

logger = get_logger(__name__)

# Curated plain-language glossary for common medical terms (fallback + augmentation)
MEDICAL_GLOSSARY: Dict[str, str] = {
    "hemoglobin": "A protein in red blood cells that carries oxygen from your lungs to the rest of your body.",
    "hba1c": "Hemoglobin A1c reflects your average blood sugar levels over roughly the past 2 to 3 months.",
    "a1c": "A blood test showing your average blood sugar level over the past 2 to 3 months.",
    "ldl": "Low-density lipoprotein, often called 'bad' cholesterol because high amounts can build up in arteries.",
    "hdl": "High-density lipoprotein, often called 'good' cholesterol because it helps remove excess cholesterol.",
    "triglycerides": "A type of fat found in the blood that the body uses for energy; elevated levels may affect heart health.",
    "hypertension": "Persistently elevated blood pressure against the walls of your arteries.",
    "tachycardia": "A faster-than-normal resting heart rate (commonly over 100 beats per minute in adults).",
    "bradycardia": "A slower-than-normal resting heart rate (commonly under 60 beats per minute in adults).",
    "creatinine": "A normal waste product filtered by the kidneys; blood levels help clinicians check kidney function.",
    "egfr": "Estimated glomerular filtration rate, an estimate of how well your kidneys are filtering blood.",
    "cbc": "Complete Blood Count, a routine blood panel measuring red cells, white cells, and platelets.",
    "tsh": "Thyroid-Stimulating Hormone, a blood test used to check how well your thyroid gland is working.",
    "bilirubin": "A yellowish substance formed when red blood cells break down, processed by the liver.",
    "crp": "C-Reactive Protein, a marker measured in blood that rises when there is inflammation in the body.",
    "anemia": "A condition where the body has fewer healthy red blood cells or less hemoglobin to carry oxygen.",
    "glucose": "Sugar in the bloodstream, which is the body's primary source of energy.",
    "spirometry": "A common breathing test that measures how much air you can inhale and exhale and how fast.",
}


class MedicalDocumentService:
    """Extracts text from uploaded records and generates plain-language summaries."""

    def __init__(self) -> None:
        self.ai = GroqAIService()

    def extract_text(self, filename: str, content_type: str, raw_bytes: bytes) -> str:
        ext = Path(filename).suffix.lower()
        if ext == ".txt" or content_type == "text/plain":
            return raw_bytes.decode("utf-8", errors="replace").strip()[:8000]

        if ext == ".pdf" or content_type == "application/pdf":
            try:
                reader = PdfReader(io.BytesIO(raw_bytes))
                pages_text = [page.extract_text() or "" for page in reader.pages[:15]]
                joined = "\n".join(pages_text).strip()
                if joined:
                    return joined[:8000]
                return "PDF uploaded successfully, but no selectable text was found (it may be a scanned image PDF)."
            except Exception as exc:
                logger.warning("PDF text extraction warning", extra={"extra_fields": {"error": str(exc)}})
                return "PDF uploaded; automated text extraction encountered a formatting issue."

        return (
            f"Image medical document uploaded ({filename}, {len(raw_bytes)} bytes). "
            "Visual scan archived safely; add any lab values or notes in your health profile for reference."
        )

    def find_glossary_terms(self, text: str) -> List[MedicalTermExplanation]:
        lower = text.lower()
        found: List[MedicalTermExplanation] = []
        for term, explanation in MEDICAL_GLOSSARY.items():
            if term in lower:
                found.append(MedicalTermExplanation(term=term.upper() if len(term) <= 4 else term.title(), plain_explanation=explanation))
        return found[:8]

    def summarize_and_explain(self, title: str, extracted_text: str) -> Tuple[str, List[MedicalTermExplanation]]:
        glossary_matches = self.find_glossary_terms(extracted_text)

        fallback_summary = (
            f"Document '{title}' has been archived and parsed ({len(extracted_text)} characters extracted). "
            + (
                f"Detected {len(glossary_matches)} medical term(s) explained below for easier reading. "
                if glossary_matches
                else "No specific glossary abbreviations were matched automatically. "
            )
            + "Review these findings with your clinician for personalized interpretation."
        )

        system_prompt = (
            "You are CareWeave AI's Personal Health Document Explainer. "
            "Summarize the uploaded medical document in clear, calm, plain English (3-5 sentences). "
            "NEVER diagnose diseases, NEVER prescribe or change medications, and ALWAYS encourage discussing results with a licensed doctor."
        )
        user_prompt = f"Document Title: {title}\n\nExtracted Content:\n{extracted_text[:3500]}"
        summary = self.ai.generate_text(system_prompt, user_prompt, fallback_summary)

        if not glossary_matches and len(extracted_text) > 20:
            ai_terms = self.ai.generate_json(
                "Extract up to 4 medical terms from the text and give 1-sentence plain-English definitions. Return JSON: {\"terms\": [{\"term\": \"...\", \"plain_explanation\": \"...\"}]}.",
                extracted_text[:2500],
                {"terms": []},
            )
            for item in ai_terms.get("terms", [])[:4]:
                if isinstance(item, dict) and item.get("term") and item.get("plain_explanation"):
                    glossary_matches.append(
                        MedicalTermExplanation(
                            term=str(item["term"])[:60],
                            plain_explanation=str(item["plain_explanation"])[:300],
                        )
                    )

        return summary, glossary_matches

    def explain_text_or_term(self, term_or_text: str) -> Tuple[str, List[MedicalTermExplanation], str]:
        matches = self.find_glossary_terms(term_or_text)
        fallback = (
            matches[0].plain_explanation
            if matches
            else (
                f"'{term_or_text}' is best reviewed alongside your full clinical context. "
                "Ask your healthcare provider what this term means specifically for your care plan."
            )
        )
        system_prompt = (
            "You explain medical terminology in simple, patient-friendly language. "
            "Provide a clear 2-3 sentence explanation. Never diagnose or prescribe."
        )
        explanation = self.ai.generate_text(system_prompt, f"Explain in plain language: {term_or_text}", fallback)
        if not matches:
            matches = [MedicalTermExplanation(term=term_or_text[:60], plain_explanation=explanation)]
        return explanation, matches, MEDICAL_SAFETY_DISCLAIMER
