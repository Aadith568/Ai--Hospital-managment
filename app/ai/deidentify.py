import re
from pydantic import BaseModel

PII_PATTERNS = [
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    (re.compile(r"\b(?:\+?\d[\d\s\-]{7,14}\d)\b"), "[REDACTED_PHONE]"),
    (re.compile(r"\bPAT-\d{3,6}\b", re.IGNORECASE), "[REDACTED_PATIENT_ID]"),
]


class DeidentifiedHospitalMetrics(BaseModel):
    """Aggregate, PII-free hospital metrics safe to pass to an AI prompt."""

    total_patients: int
    total_appointments: int
    cancelled_appointments: int
    occupied_beds: int
    total_beds: int
    low_stock_medicines: int
    total_billed: float
    total_collected: float


def strip_pii(text: str) -> str:
    """Remove emails, phone numbers, and patient codes from text before LLM prompts."""
    cleaned = text or ""
    for pattern, replacement in PII_PATTERNS:
        cleaned = pattern.sub(replacement, cleaned)
    return cleaned
