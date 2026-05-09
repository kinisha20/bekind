import pathlib

code = pathlib.Path("tests/test_m5_reviews.py").read_text(encoding="utf-8")

# Replace enum-based moderation_status assignments with plain strings
code = code.replace(
    "    from app.db.models import ReviewModerationStatus\n    rev.moderation_status = ReviewModerationStatus.APPROVED",
    "    rev.moderation_status = \"approved\""
)
code = code.replace(
    "    from app.db.models import ReviewModerationStatus\n    rev.moderation_status = ReviewModerationStatus.APPROVED",
    "    rev.moderation_status = \"approved\""
)

# Also replace any remaining ReviewModerationStatus usages in M5 tests
code = code.replace(
    "        from app.db.models import ReviewModerationStatus\n        rev.moderation_status = ReviewModerationStatus.APPROVED",
    "        rev.moderation_status = \"approved\""
)
code = code.replace(
    "        from app.db.models import PaymentTransactionStatus",
    "        # PaymentTransactionStatus imported below for status checks"
)

pathlib.Path("tests/test_m5_reviews.py").write_text(code, encoding="utf-8")

# Verify
remaining = code.count("ReviewModerationStatus")
print(f"Done. ReviewModerationStatus occurrences remaining: {remaining}")
print(code[code.find("_approved_review"):code.find("_approved_review")+300])
