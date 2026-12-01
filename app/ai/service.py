import json
import urllib.error
import urllib.request
from flask import current_app

from app.ai.deidentify import DeidentifiedHospitalMetrics, strip_pii
from app.models import Appointment, Bed, Invoice, Medicine, Patient


def collect_deidentified_metrics() -> DeidentifiedHospitalMetrics:
    """Aggregate non-identifying operational counts from the database."""
    invoices = Invoice.query.all()
    return DeidentifiedHospitalMetrics(
        total_patients=Patient.query.count(),
        total_appointments=Appointment.query.count(),
        cancelled_appointments=Appointment.query.filter_by(status="cancelled").count(),
        occupied_beds=Bed.query.filter_by(status="occupied").count(),
        total_beds=Bed.query.count(),
        low_stock_medicines=Medicine.query.filter(Medicine.stock_qty <= Medicine.reorder_level).count(),
        total_billed=round(sum(float(i.total_amount) for i in invoices), 2),
        total_collected=round(sum(float(i.paid_amount) for i in invoices), 2),
    )


def _call_gemini(prompt: str, api_key: str, model: str) -> str | None:
    """Call Google Gemini REST API with de-identified prompt; return None on failure."""
    model_name = model or "gemini-2.5-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            candidates = body.get("candidates") or []
            if candidates:
                parts = candidates[0].get("content", {}).get("parts", [])
                if parts and "text" in parts[0]:
                    return str(parts[0]["text"]).strip()
    except (urllib.error.URLError, TimeoutError, KeyError, ValueError):
        return None
    return None


def answer_admin_question(raw_question: str) -> tuple[str, str]:
    """Return (sanitized_prompt, response_text) using Gemini if configured, else deterministic analytics."""
    clean_question = strip_pii(raw_question)
    metrics = collect_deidentified_metrics()
    api_key = current_app.config.get("AI_PROVIDER_API_KEY", "").strip()
    model = current_app.config.get("AI_MODEL", "").strip()

    bed_pct = round((metrics.occupied_beds / metrics.total_beds) * 100, 1) if metrics.total_beds else 0.0
    cancel_pct = (
        round((metrics.cancelled_appointments / metrics.total_appointments) * 100, 1)
        if metrics.total_appointments
        else 0.0
    )

    if api_key:
        llm_prompt = (
            "You are CarePoint Hospital's administrative analytics assistant. "
            "Answer concisely using ONLY these de-identified metrics. Do not give medical advice.\n"
            f"Metrics: {metrics.model_dump_json()}\n"
            f"Question: {clean_question}"
        )
        llm_answer = _call_gemini(llm_prompt, api_key, model)
        if llm_answer:
            return (
                clean_question,
                f"{llm_answer}\n\nDisclaimer: Administrative support only. Review before taking operational action.",
            )

    summary = (
        "[Local deterministic analytics mode]\n"
        f"Question (de-identified): {clean_question}\n\n"
        "Operational Snapshot:\n"
        f"- Registered patients: {metrics.total_patients}\n"
        f"- Appointments: {metrics.total_appointments} total ({cancel_pct}% cancelled)\n"
        f"- Bed occupancy: {metrics.occupied_beds}/{metrics.total_beds} ({bed_pct}%)\n"
        f"- Low-stock medicines: {metrics.low_stock_medicines}\n"
        f"- Billing: ${metrics.total_collected:,.2f} collected of ${metrics.total_billed:,.2f} billed\n\n"
        "Disclaimer: Administrative support only. Review before taking operational action."
    )
    return clean_question, summary
