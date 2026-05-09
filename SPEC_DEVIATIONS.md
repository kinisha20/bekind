# BeKind — Documented Spec Deviations

> **File:** `SPEC_DEVIATIONS.md`  
> **Ref:** BeKind System Design v1.0  
> **Status:** Active  

---

## DEV-001: Prescription Metadata (M15) — DPDP Compliance Redesign

| Field | Value |
|---|---|
| **Date** | 2026-05-09 |
| **Spec says** | "Data minimization: BeKind stores no medical records, diagnoses, or prescription data. Only booking metadata is stored." (Section 6.4) |
| **What was built** | M15 originally stored full prescription content (diagnosis text, medication names, clinical notes) in BeKind's PostgreSQL database. |
| **Action taken** | **Option B implemented.** M15 redesigned to store **prescription metadata only**: booking reference, hospital, doctor name, issue date, and Cloudflare R2 object key. Clinical content (drug names, dosages, diagnosis, clinical notes) is stored exclusively in Cloudflare R2 under the patient's `user_id` path prefix with server-side encryption. BeKind's database contains only the R2 object key — not the content. |
| **DPDP status** | ✅ Compliant with DPDP Act 2023 Section 6.4 data minimization principle. |
| **Decision maker** | Product Owner |

### What M15 stores in BeKind DB (allowed)
```python
# prescription_metadata table
id            # UUID
user_id       # FK → users
booking_id    # FK → bookings
hospital_id   # FK → hospitals
doctor_name   # String(255) — display only
issued_date   # Date
document_ref  # String(500) — Cloudflare R2 object key ONLY, format: prescriptions/{user_id}/{uuid}.pdf
created_at    # DateTime
```

### What M15 does NOT store in BeKind DB
- Drug names or dosages
- Diagnosis text
- Clinical notes
- Medical history
- Any content extracted from the prescription document

---

## DEV-002: Telemedicine (M14)

| Field | Value |
|---|---|
| **Date** | 2026-05-09 |
| **Spec says** | Not mentioned in BeKind System Design v1.0 |
| **What we built** | M14 Telemedicine with video session lifecycle (scheduled → active → completed/cancelled) and real-time chat messaging. |
| **Why** | Product decision to support virtual consultations as a Phase 2 differentiating feature. Infrastructure uses Agora mock (replaceable). |
| **Risk** | WebRTC/media server infrastructure adds operational complexity not in original spec. |
| **Decision maker** | Product Owner |

---

## DEV-003: Waitlist & Queue (M12)

| Field | Value |
|---|---|
| **Date** | 2026-05-09 |
| **Spec says** | Not mentioned in BeKind System Design v1.0 |
| **What we built** | M12 Waitlist: patients join a per-hospital/slot waitlist and are auto-promoted when slots open. |
| **Why** | Operational necessity — high-demand hospitals need slot waitlist management to maximize booking conversion. |
| **Decision maker** | Product Owner |

---

## DEV-004: Referral & Loyalty (M13)

| Field | Value |
|---|---|
| **Date** | 2026-05-09 |
| **Spec says** | Not mentioned in BeKind System Design v1.0 |
| **What we built** | M13 Referral code generation, reward point accrual, and redemption against future bookings. |
| **Why** | Growth strategy — referral programs are standard for healthcare booking platforms in Indian market. |
| **Decision maker** | Product Owner |

---

## DEV-005: Module Naming / Numbering

| Field | Value |
|---|---|
| **Date** | 2026-05-09 |
| **Spec module count** | 8 core modules |
| **Codebase module count** | 17 modules (M1–M15 + M17 Emergency, M16 Pricing) |
| **Impact** | Module numbers in codebase do NOT map 1:1 to spec module numbers. Spec M3 = Service & Pricing Catalog = our `m3_service_pricing`. Spec M8 = Emergency Finder = our `m17_emergency`. |
| **Action** | No code change required. This document serves as the canonical mapping. |

### Spec → Codebase Module Map

| Spec Module | Codebase Module |
|---|---|
| M1 — Identity & Auth | `m1_identity_auth` ✅ |
| M2 — Hospital Registry | `m2_hospital_registry` ✅ |
| M3 — Service & Pricing Catalog | `m3_service_pricing` ✅ |
| M4 — Search & Discovery | `m10_search` ✅ |
| M5 — Doctor & Availability | `m11_doctors` + `m3_slot_appointment` ✅ |
| M6 — Booking Engine | `m3_slot_appointment` + `m4_payments` ✅ |
| M7 — Reviews & Ratings | `m5_reviews` ✅ |
| M8 — Emergency Finder | `m17_emergency` ✅ |
| *(not in spec)* | `m6_notifications` ✅ Good addition |
| *(not in spec)* | `m7_admin_analytics` ✅ Good addition |
| *(not in spec, DPDP ref)* | `m8_consent_gdpr` ✅ Good addition |
| *(not in spec, audit ref)* | `m9_audit_log` ✅ Good addition |
| *(not in spec)* | `m12_waitlist` → DEV-003 |
| *(not in spec)* | `m13_loyalty` → DEV-004 |
| *(not in spec)* | `m14_telemedicine` → DEV-002 |
| *(contradicts spec)* | `m15_prescriptions` → DEV-001 (redesigned) |

---

*Document maintained by Engineering. Update this file whenever a spec deviation is introduced or resolved.*
