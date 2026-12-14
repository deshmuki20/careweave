"""Medical Records router: upload, extract, summarize, list, and delete private records."""

import uuid
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status

from app.adapters.factory import get_repository, get_storage_adapter, get_telemetry_service
from app.core.security import get_current_user, sanitize_text
from app.schemas.healthcare import MedicalRecordResponse
from app.services.ai_service import MEDICAL_SAFETY_DISCLAIMER
from app.services.document_service import MedicalDocumentService

router = APIRouter(prefix="/records", tags=["Medical Records"])


@router.get("", response_model=List[MedicalRecordResponse])
def list_medical_records(current_user: dict = Depends(get_current_user)):
    items = get_repository("medical_records").query_by_pk(current_user["user_id"])
    items.sort(key=lambda r: r.get("created_at", ""), reverse=True)
    return [MedicalRecordResponse(**item) for item in items]


@router.post("/upload", response_model=MedicalRecordResponse, status_code=status.HTTP_201_CREATED)
async def upload_medical_record(
    title: str = Form(..., min_length=2, max_length=150),
    record_type: str = Form(default="lab_report"),
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
):
    if record_type not in {"lab_report", "imaging", "discharge_summary", "prescription_note", "other"}:
        record_type = "other"

    user_id = current_user["user_id"]
    storage = get_storage_adapter()
    storage_key, safe_name, size_bytes, content_type, raw_bytes = await storage.validate_and_store(
        upload=file, user_id=user_id, folder="medical_records"
    )

    doc_service = MedicalDocumentService()
    extracted_text = doc_service.extract_text(safe_name, content_type, raw_bytes)
    safe_title = sanitize_text(title, 150)
    ai_summary, term_explanations = doc_service.summarize_and_explain(safe_title, extracted_text)

    now = datetime.now(timezone.utc).isoformat()
    record_id = f"rec_{uuid.uuid4().hex[:10]}"
    record_doc = {
        "user_id": user_id,
        "record_id": record_id,
        "title": safe_title,
        "record_type": record_type,
        "file_name": safe_name,
        "file_size_bytes": size_bytes,
        "content_type": content_type,
        "storage_key": storage_key,
        "extracted_text": extracted_text,
        "ai_summary": ai_summary,
        "terminology_explanations": [t.model_dump() for t in term_explanations],
        "disclaimer": MEDICAL_SAFETY_DISCLAIMER,
        "created_at": now,
    }
    get_repository("medical_records").put_item(record_doc)
    get_telemetry_service().record_audit(
        user_id, current_user.get("role", "patient"), "medical_record_uploaded", "MedicalRecord", record_id, {"file_size": size_bytes}
    )
    return MedicalRecordResponse(**record_doc)


@router.get("/{record_id}/download")
def download_medical_record(record_id: str, current_user: dict = Depends(get_current_user)):
    item = get_repository("medical_records").get_item(current_user["user_id"], record_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical record not found.")
    raw = get_storage_adapter().read_bytes(item["storage_key"])
    return Response(
        content=raw,
        media_type=item.get("content_type", "application/octet-stream"),
        headers={"Content-Disposition": f'attachment; filename="{item["file_name"]}"'},
    )


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_medical_record(record_id: str, current_user: dict = Depends(get_current_user)):
    repo = get_repository("medical_records")
    item = repo.get_item(current_user["user_id"], record_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical record not found.")
    get_storage_adapter().delete_object(item["storage_key"])
    repo.delete_item(current_user["user_id"], record_id)
    get_telemetry_service().record_audit(
        current_user["user_id"], current_user.get("role", "patient"), "medical_record_deleted", "MedicalRecord", record_id, {}
    )
