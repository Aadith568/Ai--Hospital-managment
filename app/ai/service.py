import re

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


def answer_admin_question(
    raw_question: str, *, metrics: DeidentifiedHospitalMetrics | None = None
) -> tuple[str, str]:
    """Answer supported administrative questions using only aggregate data."""
    clean_question = strip_pii(raw_question)
    if metrics is None:
        metrics = collect_deidentified_metrics()

    bed_pct = 100 * metrics.occupied_beds / metrics.total_beds if metrics.total_beds else 0
    cancel_pct = (
        100 * metrics.cancelled_appointments / metrics.total_appointments
        if metrics.total_appointments
        else 0
    )
    topics = (
        (r"patients?|registrations?", f"Registered patients: {metrics.total_patients}"),
        (
            r"appointments?|bookings?|cancell?ations?|cancell?ed|scheduling",
            f"Appointments: {metrics.total_appointments} total, "
            f"{metrics.cancelled_appointments} cancelled ({cancel_pct:.1f}%).",
        ),
        (
            r"beds?|wards?|occupancy|capacity",
            f"Beds: {metrics.occupied_beds} occupied out of {metrics.total_beds} "
            f"({bed_pct:.1f}%).",
        ),
        (
            r"medicines?|medications?|pharmacy|inventory|stocks?",
            f"Medicines at or below reorder level: {metrics.low_stock_medicines}.",
        ),
        (
            r"billing|invoices?|payments?|collected|revenue",
            f"Billing: ${metrics.total_collected:,.2f} collected "
            f"out of ${metrics.total_billed:,.2f} billed.",
        ),
    )

    question = clean_question.casefold()
    if re.search(r"\b(?:overview|snapshot|overall|everything|all metrics)\b", question):
        answers = [answer for _, answer in topics]
    else:
        answers = [
            answer for pattern, answer in topics if re.search(rf"\b(?:{pattern})\b", question)
        ]

    if not answers:
        return clean_question, (
            "I can summarize registered patient counts, appointments, bed occupancy, "
            "low medicine stock, and billing. Try asking for an operational overview."
        )
    return clean_question, "\n".join(answers)
