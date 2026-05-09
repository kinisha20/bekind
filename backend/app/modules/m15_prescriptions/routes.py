"""M15 Prescription & Clinical Notes — FastAPI route handlers."""
from __future__ import annotations
import uuid
from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from app.core.response import success as success_resp
from app.db.models import User
from app.db.session import get_session_factory
from app.modules.m1_identity_auth.deps import get_current_user
from app.modules.m15_prescriptions import service as svc

router = APIRouter(prefix="/prescriptions", tags=["prescriptions"])

def _get_db():
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()

@router.post("", status_code=201)
def create_prescription(
    booking_id: uuid.UUID = Query(...),
    patient_id: uuid.UUID = Query(...),
    diagnosis: str | None = Query(None),
    medications: str | None = Query(None),
    instructions: str | None = Query(None),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
):
    return JSONResponse(success_resp(data=svc.create_prescription(
        db, booking_id=booking_id, doctor_id=actor.id, patient_id=patient_id,
        diagnosis=diagnosis, medications=medications, instructions=instructions,
    )), status_code=201)

@router.get("")
def list_prescriptions(
    role: str = Query("patient", pattern="^(patient|doctor)$"),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
):
    return JSONResponse(success_resp(data=svc.list_prescriptions(db, actor_id=actor.id, role=role)))

@router.get("/{prescription_id}")
def get_prescription(prescription_id: uuid.UUID, actor: User = Depends(get_current_user), db=Depends(_get_db)):
    return JSONResponse(success_resp(data=svc.get_prescription(db, prescription_id=prescription_id, actor_id=actor.id)))

@router.patch("/{prescription_id}")
def update_prescription(
    prescription_id: uuid.UUID,
    diagnosis: str | None = Query(None),
    medications: str | None = Query(None),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
):
    return JSONResponse(success_resp(data=svc.update_prescription(
        db, prescription_id=prescription_id, actor_id=actor.id,
        diagnosis=diagnosis, medications=medications,
    )))

@router.post("/{prescription_id}/finalize")
def finalize_prescription(prescription_id: uuid.UUID, actor: User = Depends(get_current_user), db=Depends(_get_db)):
    return JSONResponse(success_resp(data=svc.finalize_prescription(db, prescription_id=prescription_id, actor_id=actor.id)))

@router.post("/notes", status_code=201)
def create_note(
    booking_id: uuid.UUID = Query(...),
    content: str = Query(..., max_length=5000),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
):
    return JSONResponse(success_resp(data=svc.create_note(
        db, booking_id=booking_id, doctor_id=actor.id, content=content,
    )), status_code=201)

@router.patch("/notes/{note_id}")
def update_note(
    note_id: uuid.UUID,
    content: str = Query(..., max_length=5000),
    actor: User = Depends(get_current_user),
    db=Depends(_get_db),
):
    return JSONResponse(success_resp(data=svc.update_note(db, note_id=note_id, actor_id=actor.id, content=content)))

@router.get("/notes/booking/{booking_id}")
def get_notes(booking_id: uuid.UUID, actor: User = Depends(get_current_user), db=Depends(_get_db)):
    return JSONResponse(success_resp(data=svc.get_notes(db, booking_id=booking_id, actor_id=actor.id)))
