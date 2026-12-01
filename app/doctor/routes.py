from datetime import date, time
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from extensions import db
from app.models import (
    Appointment,
    Consultation,
    Doctor,
    DoctorLeave,
    DoctorSchedule,
    LabOrder,
    LabTest,
    Medicine,
    Patient,
    Prescription,
    PrescriptionItem,
)
from app.utils.audit import log_audit
from app.utils.decorators import role_required

doctor_bp = Blueprint("doctor", __name__, url_prefix="/doctor")


def _current_doctor():
    return Doctor.query.filter_by(user_id=current_user.id).first()


@doctor_bp.route("/dashboard")
@role_required("doctor")
def dashboard():
    doc = _current_doctor()
    appts = Appointment.query.filter_by(doctor_id=doc.id).order_by(Appointment.appointment_date.desc()).all() if doc else []
    return render_template("doctor/dashboard.html", doctor=doc, appointments=appts)


@doctor_bp.route("/schedule", methods=["GET", "POST"])
@role_required("doctor")
def schedule():
    doc = _current_doctor()
    if request.method == "POST" and doc:
        if "leave_date" in request.form:
            leave_dt = date.fromisoformat(request.form["leave_date"])
            db.session.add(DoctorLeave(doctor_id=doc.id, leave_date=leave_dt, reason=request.form.get("reason", "")))
            db.session.commit()
            flash("Leave added.", "success")
        else:
            day = request.form.get("day_of_week", type=int, default=0)
            s_parts = [int(x) for x in request.form.get("start_time", "09:00").split(":")]
            e_parts = [int(x) for x in request.form.get("end_time", "17:00").split(":")]
            db.session.add(
                DoctorSchedule(
                    doctor_id=doc.id,
                    day_of_week=day,
                    start_time=time(s_parts[0], s_parts[1]),
                    end_time=time(e_parts[0], e_parts[1]),
                    slot_minutes=request.form.get("slot_minutes", type=int, default=20),
                )
            )
            db.session.commit()
            flash("Schedule updated.", "success")
        return redirect(url_for("doctor.schedule"))
    schedules = DoctorSchedule.query.filter_by(doctor_id=doc.id).all() if doc else []
    leaves = DoctorLeave.query.filter_by(doctor_id=doc.id).all() if doc else []
    return render_template("doctor/schedule.html", schedules=schedules, leaves=leaves)


@doctor_bp.route("/appointments")
@role_required("doctor")
def appointments():
    doc = _current_doctor()
    appts = Appointment.query.filter_by(doctor_id=doc.id).all() if doc else []
    return render_template("doctor/appointments.html", appointments=appts)


@doctor_bp.route("/patients")
@role_required("doctor")
def patients():
    doc = _current_doctor()
    if not doc:
        return render_template("doctor/patients.html", patients=[])
    patient_ids = {a.patient_id for a in Appointment.query.filter_by(doctor_id=doc.id).all()}
    pts = Patient.query.filter(Patient.id.in_(patient_ids)).all() if patient_ids else []
    return render_template("doctor/patients.html", patients=pts)


@doctor_bp.route("/consultations", methods=["GET", "POST"])
@role_required("doctor")
def consultations():
    doc = _current_doctor()
    if request.method == "POST" and doc:
        patient_id = request.form.get("patient_id", type=int)
        diagnosis = request.form.get("diagnosis", "").strip()
        notes = request.form.get("notes", "").strip()
        if patient_id and diagnosis and notes:
            c = Consultation(patient_id=patient_id, doctor_id=doc.id, diagnosis=diagnosis, notes=notes)
            db.session.add(c)
            log_audit("create", "consultation", details=f"patient={patient_id}")
            db.session.commit()
            flash("Consultation recorded.", "success")
        return redirect(url_for("doctor.consultations"))
    rows = Consultation.query.filter_by(doctor_id=doc.id).order_by(Consultation.id.desc()).all() if doc else []
    return render_template("doctor/consultations.html", consultations=rows, patients=Patient.query.all())


@doctor_bp.route("/prescriptions", methods=["GET", "POST"])
@role_required("doctor")
def prescriptions():
    doc = _current_doctor()
    if request.method == "POST" and doc:
        patient_id = request.form.get("patient_id", type=int)
        med_id = request.form.get("medicine_id", type=int)
        dosage = request.form.get("dosage", "1-0-1").strip()
        qty = request.form.get("quantity", type=int, default=10)
        med = db.session.get(Medicine, med_id) if med_id else None
        if patient_id and med:
            rx = Prescription(patient_id=patient_id, doctor_id=doc.id, status="pending")
            db.session.add(rx)
            db.session.flush()
            db.session.add(
                PrescriptionItem(
                    prescription_id=rx.id,
                    medicine_id=med.id,
                    medicine_name=med.name,
                    dosage=dosage,
                    quantity=qty,
                )
            )
            log_audit("create", "prescription", rx.id)
            db.session.commit()
            flash("Prescription sent to pharmacy.", "success")
        return redirect(url_for("doctor.prescriptions"))
    rows = Prescription.query.filter_by(doctor_id=doc.id).order_by(Prescription.id.desc()).all() if doc else []
    return render_template(
        "doctor/prescriptions.html",
        prescriptions=rows,
        patients=Patient.query.all(),
        medicines=Medicine.query.filter_by(is_active=True).all(),
    )


@doctor_bp.route("/lab-orders", methods=["GET", "POST"])
@role_required("doctor")
def lab_orders():
    doc = _current_doctor()
    if request.method == "POST" and doc:
        patient_id = request.form.get("patient_id", type=int)
        test_id = request.form.get("lab_test_id", type=int)
        if patient_id and test_id:
            order = LabOrder(patient_id=patient_id, doctor_id=doc.id, lab_test_id=test_id, status="ordered")
            db.session.add(order)
            log_audit("create", "lab_order", details=f"patient={patient_id}")
            db.session.commit()
            flash("Lab order created.", "success")
        return redirect(url_for("doctor.lab_orders"))
    rows = LabOrder.query.filter_by(doctor_id=doc.id).order_by(LabOrder.id.desc()).all() if doc else []
    return render_template(
        "doctor/lab_orders.html",
        orders=rows,
        patients=Patient.query.all(),
        tests=LabTest.query.filter_by(is_active=True).all(),
    )


@doctor_bp.route("/profile")
@role_required("doctor")
def profile():
    return render_template("doctor/profile.html", doctor=_current_doctor())
