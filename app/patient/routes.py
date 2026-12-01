from datetime import date, time
from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from extensions import db
from app.models import (
    Appointment,
    Consultation,
    Doctor,
    Feedback,
    Invoice,
    LabOrder,
    Patient,
    Prescription,
)
from app.utils.audit import log_audit
from app.utils.decorators import role_required
from app.utils.export import generate_invoice_pdf, generate_qr_data_uri

patient_bp = Blueprint("patient", __name__, url_prefix="/patient")


def _current_patient():
    return Patient.query.filter_by(user_id=current_user.id).first()


@patient_bp.route("/dashboard")
@role_required("patient")
def dashboard():
    pt = _current_patient()
    appts = Appointment.query.filter_by(patient_id=pt.id).order_by(Appointment.appointment_date.desc()).all() if pt else []
    qr_uri = generate_qr_data_uri(f"CAREPOINT-PATIENT:{pt.patient_code}") if pt else ""
    return render_template("patient/dashboard.html", patient=pt, appointments=appts, qr_uri=qr_uri)


@patient_bp.route("/appointments", methods=["GET", "POST"])
@role_required("patient")
def appointments():
    pt = _current_patient()
    if request.method == "POST" and pt:
        doctor_id = request.form.get("doctor_id", type=int)
        appt_date = date.fromisoformat(request.form["appointment_date"])
        hh, mm = [int(x) for x in request.form["appointment_time"].split(":")]
        appt_time = time(hh, mm)

        conflict = Appointment.query.filter(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date == appt_date,
            Appointment.appointment_time == appt_time,
            Appointment.status != "cancelled",
        ).first()
        if conflict:
            flash("Selected slot is already booked. Please choose another time.", "warning")
            return redirect(url_for("patient.appointments")), 409

        token_no = Appointment.query.filter_by(doctor_id=doctor_id, appointment_date=appt_date).count() + 1
        appt = Appointment(
            patient_id=pt.id,
            doctor_id=doctor_id,
            appointment_date=appt_date,
            appointment_time=appt_time,
            token_number=token_no,
            reason=request.form.get("reason", "").strip(),
        )
        db.session.add(appt)
        log_audit("book", "appointment", details=f"doctor={doctor_id} date={appt_date}")
        db.session.commit()
        flash("Appointment booked!", "success")
        return redirect(url_for("patient.appointments"))

    appts = Appointment.query.filter_by(patient_id=pt.id).order_by(Appointment.appointment_date.desc()).all() if pt else []
    return render_template("patient/appointments.html", appointments=appts, doctors=Doctor.query.filter_by(is_active=True).all())


@patient_bp.route("/appointments/<int:appt_id>/cancel", methods=["POST"])
@role_required("patient")
def cancel_appointment(appt_id: int):
    pt = _current_patient()
    appt = db.session.get(Appointment, appt_id)
    if not appt or not pt or appt.patient_id != pt.id:
        abort(403)
    appt.status = "cancelled"
    log_audit("cancel", "appointment", appt.id)
    db.session.commit()
    flash("Appointment cancelled.", "info")
    return redirect(url_for("patient.appointments"))


@patient_bp.route("/history")
@role_required("patient")
def history():
    pt = _current_patient()
    rows = Consultation.query.filter_by(patient_id=pt.id).all() if pt else []
    return render_template("patient/history.html", consultations=rows)


@patient_bp.route("/prescriptions")
@role_required("patient")
def prescriptions():
    pt = _current_patient()
    rows = Prescription.query.filter_by(patient_id=pt.id).all() if pt else []
    return render_template("patient/prescriptions.html", prescriptions=rows)


@patient_bp.route("/lab-reports")
@role_required("patient")
def lab_reports():
    pt = _current_patient()
    rows = LabOrder.query.filter_by(patient_id=pt.id).all() if pt else []
    return render_template("patient/lab_reports.html", orders=rows)


@patient_bp.route("/billing")
@role_required("patient")
def billing():
    pt = _current_patient()
    rows = Invoice.query.filter_by(patient_id=pt.id).all() if pt else []
    return render_template("patient/billing.html", invoices=rows)


@patient_bp.route("/invoices/<int:invoice_id>/pdf")
@role_required("patient", "billing", "admin")
def invoice_pdf(invoice_id: int):
    invoice = db.session.get(Invoice, invoice_id)
    if not invoice:
        abort(404)
    if current_user.role == "patient":
        pt = _current_patient()
        if not pt or invoice.patient_id != pt.id:
            abort(403)
    pdf_bytes = generate_invoice_pdf(invoice, invoice.patient)
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{invoice.invoice_number}.pdf"'},
    )


@patient_bp.route("/feedback", methods=["GET", "POST"])
@role_required("patient")
def feedback():
    pt = _current_patient()
    if request.method == "POST" and pt:
        db.session.add(
            Feedback(
                patient_id=pt.id,
                doctor_id=request.form.get("doctor_id", type=int),
                rating=request.form.get("rating", type=int, default=5),
                comments=request.form.get("comments", "").strip(),
            )
        )
        db.session.commit()
        flash("Thank you for your feedback.", "success")
        return redirect(url_for("patient.feedback"))
    return render_template("patient/feedback.html", doctors=Doctor.query.filter_by(is_active=True).all())


@patient_bp.route("/profile", methods=["GET", "POST"])
@role_required("patient")
def profile():
    pt = _current_patient()
    if request.method == "POST" and pt:
        pt.phone = request.form.get("phone", pt.phone).strip()
        pt.address = request.form.get("address", "").strip()
        pt.emergency_contact_name = request.form.get("emergency_contact_name", "").strip()
        pt.emergency_contact_phone = request.form.get("emergency_contact_phone", "").strip()
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("patient.profile"))
    return render_template("patient/profile.html", patient=pt)
