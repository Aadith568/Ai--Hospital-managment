from flask import Blueprint, flash, redirect, render_template, request, url_for

from extensions import db
from app.models import (
    Appointment,
    AuditLog,
    Bed,
    Department,
    Doctor,
    Invoice,
    Patient,
    Staff,
    SystemSetting,
    User,
    Ward,
)
from app.utils.audit import log_audit
from app.utils.decorators import role_required
from app.utils.export import generate_csv_response

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("")
@admin_bp.route("/")
@role_required("admin")
def dashboard():
    total_beds = Bed.query.count()
    occupied_beds = Bed.query.filter_by(status="occupied").count()
    occupancy_pct = round((occupied_beds / total_beds) * 100) if total_beds else 0
    revenue = sum(float(inv.paid_amount) for inv in Invoice.query.all())

    stats = {
        "patients": Patient.query.filter_by(is_active=True).count(),
        "appointments_today": Appointment.query.count(),
        "bed_occupancy_pct": occupancy_pct,
        "monthly_revenue": f"${revenue:,.2f}",
    }
    return render_template("admin/dashboard.html", stats=stats)


@admin_bp.route("/doctors", methods=["GET", "POST"])
@role_required("admin")
def doctors():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        specialization = request.form.get("specialization", "").strip()
        dept_id = request.form.get("department_id", type=int)
        fee = request.form.get("consultation_fee", type=float, default=500.0)
        if full_name and email and specialization and not User.query.filter_by(email=email).first():
            user = User(email=email, full_name=full_name, role="doctor", email_verified=True)
            user.set_password("CarePoint@123")
            db.session.add(user)
            db.session.flush()
            doc = Doctor(
                user_id=user.id,
                department_id=dept_id,
                full_name=full_name,
                specialization=specialization,
                consultation_fee=fee,
            )
            db.session.add(doc)
            log_audit("create", "doctor", doc.id, f"Added {full_name}")
            db.session.commit()
            flash("Doctor added.", "success")
        else:
            flash("Invalid input or email already exists.", "warning")
        return redirect(url_for("admin.doctors"))

    return render_template(
        "admin/doctors.html",
        doctors=Doctor.query.all(),
        departments=Department.query.filter_by(is_active=True).all(),
    )


@admin_bp.route("/patients")
@role_required("admin")
def patients():
    q = request.args.get("q", "").strip()
    query = Patient.query
    if q:
        query = query.filter(Patient.full_name.ilike(f"%{q}%") | Patient.phone.ilike(f"%{q}%"))
    return render_template("admin/patients.html", patients=query.order_by(Patient.id.desc()).all(), q=q)


@admin_bp.route("/staff", methods=["GET", "POST"])
@role_required("admin")
def staff():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        role_title = request.form.get("role_title", "").strip()
        phone = request.form.get("phone", "").strip()
        if full_name and role_title:
            member = Staff(full_name=full_name, role_title=role_title, phone=phone)
            db.session.add(member)
            log_audit("create", "staff", member.id, full_name)
            db.session.commit()
            flash("Staff member added.", "success")
        return redirect(url_for("admin.staff"))
    return render_template("admin/staff.html", staff_list=Staff.query.all())


@admin_bp.route("/departments", methods=["GET", "POST"])
@role_required("admin")
def departments():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        if name and not Department.query.filter_by(name=name).first():
            dept = Department(name=name, description=description)
            db.session.add(dept)
            log_audit("create", "department", details=name)
            db.session.commit()
            flash("Department created.", "success")
        return redirect(url_for("admin.departments"))
    return render_template("admin/departments.html", departments=Department.query.all())


@admin_bp.route("/appointments")
@role_required("admin")
def appointments():
    appts = Appointment.query.order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc()).all()
    return render_template("admin/appointments.html", appointments=appts)


@admin_bp.route("/wards", methods=["GET", "POST"])
@role_required("admin")
def wards():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        ward_type = request.form.get("ward_type", "General").strip()
        daily_rate = request.form.get("daily_rate", type=float, default=1000.0)
        bed_count = request.form.get("bed_count", type=int, default=4)
        if name and not Ward.query.filter_by(name=name).first():
            ward = Ward(name=name, ward_type=ward_type, daily_rate=daily_rate)
            db.session.add(ward)
            db.session.flush()
            for idx in range(1, max(1, bed_count) + 1):
                db.session.add(Bed(ward_id=ward.id, bed_number=f"{name[:2].upper()}-{idx:02d}", status="available"))
            log_audit("create", "ward", ward.id, name)
            db.session.commit()
            flash("Ward and beds created.", "success")
        return redirect(url_for("admin.wards"))
    return render_template("admin/wards.html", wards=Ward.query.all())


@admin_bp.route("/users", methods=["GET", "POST"])
@role_required("admin")
def users():
    if request.method == "POST":
        user_id = request.form.get("toggle_user_id", type=int)
        user = db.session.get(User, user_id) if user_id else None
        if user and user.role != "admin":
            user.is_active = not user.is_active
            log_audit("toggle_user", "user", user.id, f"active={user.is_active}")
            db.session.commit()
            flash("User status updated.", "success")
        return redirect(url_for("admin.users"))
    return render_template("admin/users.html", users=User.query.order_by(User.id.desc()).all())


@admin_bp.route("/reports")
@role_required("admin")
def reports():
    if request.args.get("export") == "csv":
        rows = [
            [a.id, a.patient.full_name, a.doctor.full_name, str(a.appointment_date), a.status]
            for a in Appointment.query.all()
        ]
        return generate_csv_response("appointments_report.csv", ["ID", "Patient", "Doctor", "Date", "Status"], rows)
    return render_template(
        "admin/reports.html",
        appointment_count=Appointment.query.count(),
        invoice_count=Invoice.query.count(),
        patient_count=Patient.query.count(),
    )


@admin_bp.route("/audit-logs")
@role_required("admin")
def audit_logs():
    logs = AuditLog.query.order_by(AuditLog.id.desc()).limit(100).all()
    return render_template("admin/audit_logs.html", logs=logs)


@admin_bp.route("/settings", methods=["GET", "POST"])
@role_required("admin")
def settings():
    if request.method == "POST":
        for key in ("hospital_name", "tax_rate_pct", "slot_length_min"):
            val = request.form.get(key, "").strip()
            if val:
                row = SystemSetting.query.filter_by(setting_key=key).first()
                if row:
                    row.setting_value = val
                else:
                    db.session.add(SystemSetting(setting_key=key, setting_value=val))
        log_audit("update", "system_settings")
        db.session.commit()
        flash("Settings saved.", "success")
        return redirect(url_for("admin.settings"))
    items = {s.setting_key: s.setting_value for s in SystemSetting.query.all()}
    return render_template("admin/settings.html", settings=items)
