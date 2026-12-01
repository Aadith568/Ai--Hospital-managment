from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from extensions import db, socketio
from app.models import Admission, Bed, Patient, Vital, Ward
from app.models.core import utcnow
from app.utils.audit import log_audit
from app.utils.decorators import role_required

nurse_bp = Blueprint("nurse", __name__, url_prefix="/nurse")


@nurse_bp.route("/dashboard")
@role_required("nurse")
def dashboard():
    return render_template(
        "nurse/dashboard.html",
        available_beds=Bed.query.filter_by(status="available").count(),
        occupied_beds=Bed.query.filter_by(status="occupied").count(),
        active_admissions=Admission.query.filter_by(status="admitted").count(),
    )


@nurse_bp.route("/beds")
@role_required("nurse")
def beds():
    return render_template("nurse/beds.html", wards=Ward.query.all(), beds=Bed.query.all())


@nurse_bp.route("/admissions", methods=["GET", "POST"])
@role_required("nurse")
def admissions():
    if request.method == "POST":
        discharge_id = request.form.get("discharge_id", type=int)
        if discharge_id:
            adm = db.session.get(Admission, discharge_id)
            if adm and adm.status == "admitted":
                adm.status = "discharged"
                adm.discharged_at = utcnow()
                adm.bed.status = "available"
                log_audit("discharge", "admission", adm.id)
                db.session.commit()
                socketio.emit("bed_updated", {"bed_id": adm.bed_id, "status": "available"})
                flash("Patient discharged and bed freed.", "success")
        return redirect(url_for("nurse.admissions"))
    return render_template("nurse/admissions.html", admissions=Admission.query.order_by(Admission.id.desc()).all())


@nurse_bp.route("/vitals", methods=["GET", "POST"])
@role_required("nurse")
def vitals():
    if request.method == "POST":
        patient_id = request.form.get("patient_id", type=int)
        if patient_id:
            v = Vital(
                patient_id=patient_id,
                recorded_by=current_user.id,
                blood_pressure=request.form.get("blood_pressure", "").strip(),
                pulse_bpm=request.form.get("pulse_bpm", type=int),
                temperature_c=request.form.get("temperature_c", type=float),
                spo2=request.form.get("spo2", type=int),
                weight_kg=request.form.get("weight_kg", type=float),
                nursing_notes=request.form.get("nursing_notes", "").strip(),
            )
            db.session.add(v)
            log_audit("create", "vital", details=f"patient={patient_id}")
            db.session.commit()
            flash("Vitals recorded.", "success")
        return redirect(url_for("nurse.vitals"))
    return render_template("nurse/vitals.html", vitals=Vital.query.order_by(Vital.id.desc()).all(), patients=Patient.query.all())
