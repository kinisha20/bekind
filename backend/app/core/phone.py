from __future__ import annotations

import re


def normalize_phone(phone: str) -> str:
    # Keep only digits; accept +91 prefix variants.
    digits = re.sub(r"\D+", "", phone or "")
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    return digits


def validate_phone(phone: str) -> str:
    digits = normalize_phone(phone)
    if not re.fullmatch(r"[0-9]{10}", digits):
        raise ValueError("Phone must be 10 digits")
    # Indian mobile numbers start with 6, 7, 8, or 9
    if digits[0] not in "6789":
        raise ValueError("Invalid Indian mobile number format")
    return digits

