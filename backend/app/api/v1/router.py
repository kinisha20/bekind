from __future__ import annotations

from fastapi import APIRouter

from app.modules.m1_identity_auth.routes import router as auth_router
from app.modules.m2_hospital_registry.routes import router as hospital_router
from app.modules.m3_service_pricing.routes import router as pricing_router
from app.modules.m3_slot_appointment.routes import router as slot_router
from app.modules.m4_payments.routes import router as payment_router
from app.modules.m5_reviews.routes import router as review_router
from app.modules.m6_notifications.routes import router as notification_router
from app.modules.m7_admin_analytics.routes import router as analytics_router
from app.modules.m8_consent_gdpr.routes import router as consent_router
from app.modules.m9_audit_log.routes import router as audit_router
from app.modules.m10_search.routes import router as search_router
from app.modules.m11_doctors.routes import router as doctor_router
from app.modules.m12_waitlist.routes import router as waitlist_router
from app.modules.m13_loyalty.routes import router as loyalty_router
from app.modules.m14_telemedicine.routes import router as telemedicine_router
from app.modules.m15_prescriptions.routes import router as prescriptions_router
from app.modules.m17_emergency.routes import router as emergency_router


api_router = APIRouter(prefix="/v1")
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(hospital_router, tags=["hospitals"])
api_router.include_router(pricing_router, tags=["services", "pricing"])
api_router.include_router(slot_router, tags=["slots", "appointments"])
api_router.include_router(payment_router, tags=["payments"])
api_router.include_router(review_router, tags=["reviews"])
api_router.include_router(notification_router, tags=["notifications"])
api_router.include_router(analytics_router, tags=["admin", "analytics"])
api_router.include_router(consent_router, tags=["consent", "gdpr"])
api_router.include_router(audit_router, tags=["audit", "compliance"])
api_router.include_router(search_router, tags=["search", "discovery"])
api_router.include_router(doctor_router, tags=["doctors"])
api_router.include_router(waitlist_router, tags=["waitlist", "queue"])
api_router.include_router(loyalty_router, tags=["loyalty", "referral"])
api_router.include_router(telemedicine_router, tags=["telemedicine"])
api_router.include_router(prescriptions_router, tags=["prescriptions"])
api_router.include_router(emergency_router, tags=["emergency"])




