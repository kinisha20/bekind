"""M3 — Slot & Appointment Engine: FastAPI route handlers."""
from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse, Response

from app.core.errors import ApiError, ApiException
from app.core.response import success as success_resp
from app.db.models import User
from app.modules.m1_identity_auth.deps import get_current_user
from app.modules.m2_hospital_registry.deps import require_own_hospital_admin
from app.modules.m3_slot_appointment.schemas import (
    AppointmentCreateRequest,
    BulkSlotCreateRequest,
)
from app.modules.m3_slot_appointment import service as svc

router = APIRouter()


# ─────────────────────────────────────────────────────────────────────────────
# Slots
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/slots")
def list_slots(
    hospital_id: uuid.UUID = Query(...),
    date_param: date = Query(..., alias="date"),
    doctor_id: uuid.UUID | None = Query(None),
) -> JSONResponse:
    try:
        # Validate date format — FastAPI's date type already ensures YYYY-MM-DD
        slots = svc.list_slots(
            hospital_id=hospital_id,
            slot_date=date_param,
            doctor_id=doctor_id,
        )
        return JSONResponse(success_resp(data=slots, pagination={"total": len(slots)}))
    except ValueError as e:
        raise ApiException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error=ApiError(code="invalid_date", message=str(e)),
        )
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="hospital_not_found", message=str(e)),
        )


@router.post("/hospitals/{hospital_id}/slots/bulk", status_code=status.HTTP_201_CREATED)
def bulk_create_slots(
    hospital_id: uuid.UUID,
    payload: BulkSlotCreateRequest,
    _actor: User = Depends(require_own_hospital_admin),
) -> JSONResponse:
    try:
        result = svc.bulk_create_slots(
            hospital_id=hospital_id,
            data=payload.model_dump(),
        )
        return JSONResponse(success_resp(data=result), status_code=status.HTTP_201_CREATED)
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="hospital_not_found", message=str(e)),
        )


# ─────────────────────────────────────────────────────────────────────────────
# Appointments
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/appointments", status_code=status.HTTP_201_CREATED)
def create_appointment(
    payload: AppointmentCreateRequest,
    current: User = Depends(get_current_user),
    idempotency_key: str | None = None,
) -> JSONResponse:
    redis_client = None
    try:
        from app.db.redis import get_redis_client
        redis_client = get_redis_client()
    except Exception:
        pass

    # Idempotency-Key: return cached response if seen within 24h
    if idempotency_key and redis_client is not None:
        cached = redis_client.get(f"idem:{idempotency_key}")
        if cached:
            import json
            return JSONResponse(json.loads(cached), status_code=status.HTTP_201_CREATED)

    try:
        result = svc.create_appointment(
            user_id=current.id,
            data=payload.model_dump(),
            redis_client=redis_client,
        )
        response_body = success_resp(data=result)

        # Cache idempotency response for 24h
        if idempotency_key and redis_client is not None:
            import json
            redis_client.set(f"idem:{idempotency_key}", json.dumps(response_body), ttl_seconds=86400)

        return JSONResponse(response_body, status_code=status.HTTP_201_CREATED)
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="not_found", message=str(e)),
        )
    except svc.SlotLockTimeout as e:
        raise ApiException(
            status_code=status.HTTP_409_CONFLICT,
            error=ApiError(code="SLOT_TEMPORARILY_UNAVAILABLE", message=str(e)),
        )
    except svc.ConflictError as e:
        raise ApiException(
            status_code=status.HTTP_409_CONFLICT,
            error=ApiError(code="SLOT_ALREADY_BOOKED", message=str(e)),
        )
    except ValueError as e:
        code = "MAX_PENDING_BOOKINGS_REACHED" if "MAX_PENDING" in str(e) else "validation_error"
        raise ApiException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error=ApiError(code=code, message=str(e)),
        )


@router.get("/appointments")
def list_appointments(
    status_filter: str | None = Query(None, alias="status"),
    current: User = Depends(get_current_user),
) -> JSONResponse:
    results = svc.list_appointments(user_id=current.id, status=status_filter)
    return JSONResponse(success_resp(data=results, pagination={"total": len(results)}))


@router.get("/appointments/{appointment_id}")
def get_appointment(
    appointment_id: uuid.UUID,
    current: User = Depends(get_current_user),
) -> JSONResponse:
    try:
        result = svc.get_appointment(appointment_id=appointment_id, user_id=current.id)
        return JSONResponse(success_resp(data=result))
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="not_found", message=str(e)),
        )
    except PermissionError as e:
        raise ApiException(
            status_code=status.HTTP_403_FORBIDDEN,
            error=ApiError(code="forbidden", message=str(e)),
        )


@router.delete("/appointments/{appointment_id}")
def cancel_appointment(
    appointment_id: uuid.UUID,
    current: User = Depends(get_current_user),
) -> JSONResponse:
    try:
        result = svc.cancel_appointment(appointment_id=appointment_id, user_id=current.id)
        # Notify: queue cancellation email
        try:
            from app.core.celery_app import celery_app
            celery_app.send_task("send_cancellation_notification", args=[str(appointment_id)])
        except Exception:
            pass
        return JSONResponse(success_resp(data=result))
    except LookupError as e:
        raise ApiException(
            status_code=status.HTTP_404_NOT_FOUND,
            error=ApiError(code="not_found", message=str(e)),
        )
    except PermissionError as e:
        raise ApiException(
            status_code=status.HTTP_403_FORBIDDEN,
            error=ApiError(code="forbidden", message=str(e)),
        )
    except ValueError as e:
        raise ApiException(
            status_code=status.HTTP_400_BAD_REQUEST,
            error=ApiError(code="cancel_error", message=str(e)),
        )
