"""Doctor Discovery router (sample synthetic directory)."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.adapters.dynamodb_adapter import get_repository
from app.core.security import get_current_user
from app.schemas.doctors import DoctorResponse

router = APIRouter(prefix="/doctors", tags=["Doctors"])


@router.get("", response_model=List[DoctorResponse])
def list_doctors(
    search: Optional[str] = Query(default=None, max_length=100),
    specialty: Optional[str] = Query(default=None, max_length=80),
    consultation_mode: Optional[str] = Query(default=None, max_length=30),
    current_user: dict = Depends(get_current_user),
):
    doctors = get_repository("doctors").scan_all()
    if specialty and specialty.lower() != "all":
        doctors = [d for d in doctors if d.get("specialty", "").lower() == specialty.lower()]
    if consultation_mode and consultation_mode.lower() != "all":
        doctors = [d for d in doctors if d.get("consultation_mode", "").lower() == consultation_mode.lower()]
    if search:
        q = search.lower().strip()
        doctors = [
            d
            for d in doctors
            if q in d.get("full_name", "").lower()
            or q in d.get("specialty", "").lower()
            or q in d.get("hospital_name", "").lower()
            or q in d.get("city", "").lower()
        ]
    doctors.sort(key=lambda d: d.get("rating", 0), reverse=True)
    return [DoctorResponse(**d) for d in doctors]


@router.get("/{doctor_id}", response_model=DoctorResponse)
def get_doctor(doctor_id: str, current_user: dict = Depends(get_current_user)):
    doc = get_repository("doctors").get_item(doctor_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor profile not found.")
    return DoctorResponse(**doc)
