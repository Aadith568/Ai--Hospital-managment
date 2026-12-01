from datetime import date, time
from flask import Blueprint, flash, redirect, render_template, request, url_for

from extensions import db, socketio
from app.models import Admission, Appointment, Bed, Doctor, Patient
from app.utils.audit import log_audit
from app.utils.decorators import role_required

receptionist_bp = Blueprint("receptionist", __name__, url_prefix="/receptionist")


@receptionist_bp.route("/dashboard")
@role_required("receptionist")
def dashboard():
    return render_template(
        "receptionist/dashboard.html",
        patients_count=Patient.query.count(),
        appointments_count=Appointment.query.count(),
        available_beds=Bed.query.filter_by(status="available").count(),
    )


@receptionist_bp.route("/patients", methods=["GET", "POST"])
@role_required("receptionist")
def patients():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        phone = request.form.get("phone", "").strip()
        if full_name and phone:
            next_id = Patient.query.count() + 1
            pt = Patient(patient_code=f"PAT-{next_id:04d}", full_name=full_name, phone=phone)
            db.session.add(pt)
            log_audit("create", "patient", details=full_name)
            db.session.commit()
            flash("Patient registered.", "success")
        return redirect(url_for("receptionist.patients"))
    return render_template("receptionist/patients.html", patients=Patient.query.order_by(Patient.id.desc()).all())


@receptionist_bp.route("/appointments", methods=["GET", "POST"])
@role_required("receptionist")
def appointments():
    if request.method == "POST":
        patient_id = request.form.get("patient_id", type=int)
        doctor_id = request.form.get("doctor_id", type=int)
        appt_date = date.fromisoformat(request.form["appointment_date"])
        hh, mm = [int(x) for x in request.form["appointment_time"].split(":")]
        appt_time = time(hh, mm)
        token_no = Appointment.query.filter_by(doctor_id=doctor_id, appointment_date=appt_date).count() + 1
        appt = Appointment(
            patient_id=patient_id,
            doctor_id=doctor_id,
            appointment_date=appt_date,
            appointment_time=appt_time,
            token_number=token_no,
            is_walk_in=bool(request.form.get("is_walk_in")),
        )
        db.session.add(appt)
        db.session.commit()
        socketio.emit("queue_updated", {"token": token_no, "doctor_id": doctor_id})
        flash(f"Appointment scheduled (Token #{token_no}).", "success")
        return redirect(url_for("receptionist.appointments"))
    return render_template(
        "receptionist/appointments.html",
        appointments=Appointment.query.order_by(Appointment.id.desc()).all(),
        patients=Patient.query.all(),
        doctors=Doctor.query.filter_by(is_active=True).all(),
    )


@receptionist_bp.route("/queue")
@role_required("receptionist")
def queue():
    today_appts = Appointment.query.order_by(Appointment.token_number.asc()).all()
    return render_template("receptionist/queue.html", appointments=today_appts)


@receptionist_bp.route("/admissions", methods=["GET", "POST"])
@role_required("receptionist")
def admissions():
    if request.method == "POST":
        patient_id = request.form.get("patient_id", type=int)
        bed_id = request.form.get("bed_id", type=int)
        bed = db.session.get(Bed, bed_id) if bed_id else None
        if patient_id and bed and bed.status == "available":
            bed.status = "occupied"
            db.session.add(Admission(patient_id=patient_id, bed_id=bed.id, status="admitted"))
            db.session.commit()
            flash("Patient admitted.", "success")
        return redirect(url_for("receptionist.admissions"))
    return render_template(
        "receptionist/admissions.html",
        admissions=Admission.query.order_by(Admission.id.desc()).all(),
        patients=Patient.query.all(),
        beds=Bed.query.filter_by(status="available").all(),
    )
