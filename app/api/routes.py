import os
from datetime import date, time, timedelta
from decimal import Decimal
from flask import Blueprint, current_app, jsonify, request
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from app.ai.service import answer_admin_question, collect_deidentified_metrics
from app.models import (
    AIQueryLog,
    Admission,
    Appointment,
    AuditLog,
    Bed,
    Consultation,
    Department,
    Doctor,
    Feedback,
    Invoice,
    InvoiceItem,
    LabOrder,
    LabResult,
    LabTest,
    MedicalRecord,
    Medicine,
    Patient,
    Payment,
    Prescription,
    PrescriptionItem,
    StockTransaction,
    User,
    Vital,
    Ward,
)
from app.models.core import utcnow
from app.utils.audit import log_audit
from app.utils.decorators import role_required
from app.utils.uploads import save_validated_upload

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/health")
def health():
    return jsonify({"status": "ok", "service": "CarePoint API"})


@api_bp.route("/ready")
def readiness():
    try:
        with db.engine.connect() as connection:
            connection.execute(select(User.id).limit(1))
    except SQLAlchemyError:
        return jsonify({"status": "unavailable"}), 503
    return jsonify({"status": "ok"})


@api_bp.route("/auth/me")
def me():
    if not current_user.is_authenticated:
        return jsonify({"authenticated": False, "user": None}), 200
    return jsonify(
        {
            "authenticated": True,
            "user": {
                "id": current_user.id,
                "email": current_user.email,
                "full_name": current_user.full_name,
                "role": current_user.role,
            },
        }
    )


@api_bp.route("/auth/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"error": "Invalid credentials"}), 401
    if not user.is_active:
        return jsonify({"error": "Account deactivated"}), 403
    if user.locked_until and user.locked_until > utcnow():
        return jsonify({"error": "Account temporarily locked due to failed logins"}), 423
    if not user.check_password(password):
        user.failed_login_count += 1
        if user.failed_login_count >= 5:
            user.locked_until = utcnow() + timedelta(minutes=15)
            log_audit("account_locked", "user", user.id, "5 failed API login attempts")
        db.session.commit()
        return jsonify({"error": "Invalid credentials"}), 401

    user.failed_login_count = 0
    user.locked_until = None
    login_user(user, remember=data.get("remember") is True)
    log_audit("api_login", "user", user.id)
    db.session.commit()
    return jsonify(
        {
            "user": {
                "id": user.id,
                "email": user.email,
                "full_name": user.full_name,
                "role": user.role,
            }
        }
    )


@api_bp.route("/auth/register", methods=["POST"])
def api_register():
    data = request.get_json(silent=True) or {}
    full_name = str(data.get("full_name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    phone = str(data.get("phone", "")).strip()
    password = str(data.get("password", ""))
    if not full_name or not email or not phone or len(password) < 6:
        return jsonify({"error": "All fields required (password min 6 chars)"}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 409

    user = User(email=email, full_name=full_name, role="patient", email_verified=False, is_active=True)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()
    pt = Patient(user_id=user.id, patient_code=f"PAT-{user.id:04d}", full_name=full_name, phone=phone)
    db.session.add(pt)
    db.session.commit()
    return jsonify({"message": "Registered", "patient_code": pt.patient_code}), 201


@api_bp.route("/auth/logout", methods=["POST"])
@login_required
def api_logout():
    logout_user()
    return jsonify({"message": "Logged out"})


@api_bp.route("/admin/overview")
@role_required("admin")
def admin_overview():
    total_beds = Bed.query.count()
    occupied = Bed.query.filter_by(status="occupied").count()
    invoices = Invoice.query.all()
    return jsonify(
        {
            "patients": Patient.query.count(),
            "doctors": Doctor.query.count(),
            "appointments": Appointment.query.count(),
            "occupied_beds": occupied,
            "total_beds": total_beds,
            "revenue_collected": round(sum(float(i.paid_amount) for i in invoices), 2),
            "departments": [{"id": d.id, "name": d.name, "description": d.description} for d in Department.query.all()],
            "users": [
                {"id": u.id, "full_name": u.full_name, "email": u.email, "role": u.role, "is_active": u.is_active}
                for u in User.query.order_by(User.id.desc()).limit(30).all()
            ],
            "audit_logs": [
                {"id": l.id, "action": l.action, "entity": l.entity, "created_at": l.created_at.isoformat()}
                for l in AuditLog.query.order_by(AuditLog.id.desc()).limit(15).all()
            ],
        }
    )


@api_bp.route("/admin/departments", methods=["POST"])
@role_required("admin")
def admin_create_department():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    if not name:
        return jsonify({"error": "Name required"}), 400
    if Department.query.filter_by(name=name).first():
        return jsonify({"error": "Department exists"}), 409
    dept = Department(name=name, description=str(data.get("description", "")).strip())
    db.session.add(dept)
    log_audit("create", "department", details=name)
    db.session.commit()
    return jsonify({"id": dept.id, "name": dept.name, "description": dept.description}), 201


@api_bp.route("/admin/doctors", methods=["POST"])
@role_required("admin")
def admin_create_doctor():
    data = request.get_json(silent=True) or {}
    full_name = str(data.get("full_name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    specialization = str(data.get("specialization", "")).strip()
    if not full_name or not email or not specialization:
        return jsonify({"error": "full_name, email, specialization required"}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already exists"}), 409
    user = User(email=email, full_name=full_name, role="doctor", email_verified=True)
    user.set_password("CarePoint@123")
    db.session.add(user)
    db.session.flush()
    doc = Doctor(
        user_id=user.id,
        department_id=data.get("department_id"),
        full_name=full_name,
        specialization=specialization,
        consultation_fee=data.get("consultation_fee", 500),
    )
    db.session.add(doc)
    log_audit("create", "doctor", doc.id, full_name)
    db.session.commit()
    return jsonify({"id": doc.id, "full_name": doc.full_name}), 201


@api_bp.route("/admin/wards", methods=["POST"])
@role_required("admin")
def admin_create_ward():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    if not name or Ward.query.filter_by(name=name).first():
        return jsonify({"error": "Unique ward name required"}), 400
    ward = Ward(name=name, ward_type=str(data.get("ward_type", "General")), daily_rate=data.get("daily_rate", 1500))
    db.session.add(ward)
    db.session.flush()
    bed_count = max(1, int(data.get("bed_count", 4)))
    for idx in range(1, bed_count + 1):
        db.session.add(Bed(ward_id=ward.id, bed_number=f"{name[:2].upper()}-{idx:02d}", status="available"))
    db.session.commit()
    return jsonify({"id": ward.id, "name": ward.name, "beds": bed_count}), 201


@api_bp.route("/admin/users/<int:user_id>/toggle", methods=["POST"])
@role_required("admin")
def admin_toggle_user(user_id: int):
    user = db.session.get(User, user_id)
    if not user or user.role == "admin":
        return jsonify({"error": "Cannot toggle this user"}), 400
    user.is_active = not user.is_active
    log_audit("toggle_user", "user", user.id, f"active={user.is_active}")
    db.session.commit()
    return jsonify({"id": user.id, "is_active": user.is_active})


@api_bp.route("/ai/assistant", methods=["POST"])
@role_required("admin")
def api_ai_assistant():
    data = request.get_json(silent=True) or {}
    question = str(data.get("question", "")).strip()
    if not question:
        return jsonify({"error": "Question required"}), 400
    metrics = collect_deidentified_metrics()
    clean_q, answer = answer_admin_question(question, metrics=metrics)
    db.session.add(AIQueryLog(user_id=current_user.id, prompt_summary=clean_q[:500], response_summary=answer[:1000]))
    db.session.commit()
    return jsonify({"question": clean_q, "answer": answer, "metrics": metrics.model_dump()})


@api_bp.route("/appointments", methods=["GET", "POST"])
@login_required
def api_appointments():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        doctor_id = data.get("doctor_id")
        appt_date = date.fromisoformat(data["appointment_date"])
        hh, mm = [int(x) for x in data["appointment_time"].split(":")]
        appt_time = time(hh, mm)

        if current_user.role == "patient":
            pt = Patient.query.filter_by(user_id=current_user.id).first()
            patient_id = pt.id if pt else None
        else:
            patient_id = data.get("patient_id")

        if not patient_id or not doctor_id:
            return jsonify({"error": "patient_id and doctor_id required"}), 400

        conflict = Appointment.query.filter(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date == appt_date,
            Appointment.appointment_time == appt_time,
            Appointment.status != "cancelled",
        ).first()
        if conflict:
            return jsonify({"error": "Slot already booked"}), 409

        token_no = Appointment.query.filter_by(doctor_id=doctor_id, appointment_date=appt_date).count() + 1
        appt = Appointment(
            patient_id=patient_id,
            doctor_id=doctor_id,
            appointment_date=appt_date,
            appointment_time=appt_time,
            token_number=token_no,
            reason=str(data.get("reason", "")).strip(),
        )
        db.session.add(appt)
        db.session.commit()
        return jsonify({"id": appt.id, "token_number": token_no, "status": appt.status}), 201

    query = Appointment.query
    if current_user.role == "patient":
        pt = Patient.query.filter_by(user_id=current_user.id).first()
        query = query.filter_by(patient_id=pt.id) if pt else query.filter_by(id=-1)
    elif current_user.role == "doctor":
        doc = Doctor.query.filter_by(user_id=current_user.id).first()
        query = query.filter_by(doctor_id=doc.id) if doc else query.filter_by(id=-1)

    appts = query.order_by(Appointment.appointment_date.desc()).all()
    return jsonify(
        {
            "appointments": [
                {
                    "id": a.id,
                    "patient_name": a.patient.full_name,
                    "doctor_name": a.doctor.full_name,
                    "date": str(a.appointment_date),
                    "time": str(a.appointment_time),
                    "token": a.token_number,
                    "status": a.status,
                }
                for a in appts
            ],
            "doctors": [{"id": d.id, "full_name": d.full_name, "specialization": d.specialization} for d in Doctor.query.all()],
            "patients": [{"id": p.id, "full_name": p.full_name, "patient_code": p.patient_code} for p in Patient.query.all()],
        }
    )


@api_bp.route("/appointments/<int:appt_id>/cancel", methods=["POST"])
@login_required
def api_cancel_appointment(appt_id: int):
    appt = db.session.get(Appointment, appt_id)
    if not appt:
        return jsonify({"error": "Not found"}), 404
    if current_user.role == "patient":
        pt = Patient.query.filter_by(user_id=current_user.id).first()
        if not pt or appt.patient_id != pt.id:
            return jsonify({"error": "Forbidden"}), 403
    appt.status = "cancelled"
    db.session.commit()
    return jsonify({"id": appt.id, "status": appt.status})


@api_bp.route("/doctor/consultations", methods=["POST"])
@role_required("doctor")
def api_create_consultation():
    data = request.get_json(silent=True) or {}
    doc = Doctor.query.filter_by(user_id=current_user.id).first()
    patient_id = data.get("patient_id")
    diagnosis = str(data.get("diagnosis", "")).strip()
    notes = str(data.get("notes", "")).strip()
    if not doc or not patient_id or not diagnosis or not notes:
        return jsonify({"error": "patient_id, diagnosis, notes required"}), 400
    c = Consultation(patient_id=patient_id, doctor_id=doc.id, diagnosis=diagnosis, notes=notes)
    db.session.add(c)
    db.session.commit()
    return jsonify({"id": c.id}), 201


@api_bp.route("/doctor/prescriptions", methods=["POST"])
@role_required("doctor")
def api_create_prescription():
    data = request.get_json(silent=True) or {}
    doc = Doctor.query.filter_by(user_id=current_user.id).first()
    patient_id = data.get("patient_id")
    medicine_id = data.get("medicine_id")
    med = db.session.get(Medicine, medicine_id) if medicine_id else None
    if not doc or not patient_id or not med:
        return jsonify({"error": "Valid patient_id and medicine_id required"}), 400
    rx = Prescription(patient_id=patient_id, doctor_id=doc.id, status="pending")
    db.session.add(rx)
    db.session.flush()
    db.session.add(
        PrescriptionItem(
            prescription_id=rx.id,
            medicine_id=med.id,
            medicine_name=med.name,
            dosage=str(data.get("dosage", "1-0-1")),
            quantity=int(data.get("quantity", 5)),
        )
    )
    db.session.commit()
    return jsonify({"id": rx.id}), 201


@api_bp.route("/doctor/lab-orders", methods=["POST"])
@role_required("doctor")
def api_create_lab_order():
    data = request.get_json(silent=True) or {}
    doc = Doctor.query.filter_by(user_id=current_user.id).first()
    if not doc or not data.get("patient_id") or not data.get("lab_test_id"):
        return jsonify({"error": "patient_id and lab_test_id required"}), 400
    order = LabOrder(patient_id=data["patient_id"], doctor_id=doc.id, lab_test_id=data["lab_test_id"], status="ordered")
    db.session.add(order)
    db.session.commit()
    return jsonify({"id": order.id}), 201


@api_bp.route("/receptionist/patients", methods=["POST"])
@role_required("receptionist", "admin")
def api_register_patient():
    data = request.get_json(silent=True) or {}
    full_name = str(data.get("full_name", "")).strip()
    phone = str(data.get("phone", "")).strip()
    if not full_name or not phone:
        return jsonify({"error": "full_name and phone required"}), 400
    next_id = Patient.query.count() + 1
    pt = Patient(patient_code=f"PAT-{next_id:04d}", full_name=full_name, phone=phone)
    db.session.add(pt)
    db.session.commit()
    return jsonify({"id": pt.id, "patient_code": pt.patient_code}), 201


@api_bp.route("/receptionist/admissions", methods=["POST"])
@role_required("receptionist", "nurse", "admin")
def api_admit_patient():
    data = request.get_json(silent=True) or {}
    bed = db.session.get(Bed, data.get("bed_id"))
    if not data.get("patient_id") or not bed or bed.status != "available":
        return jsonify({"error": "Valid patient_id and available bed_id required"}), 400
    bed.status = "occupied"
    adm = Admission(patient_id=data["patient_id"], bed_id=bed.id, status="admitted")
    db.session.add(adm)
    db.session.commit()
    return jsonify({"id": adm.id}), 201


@api_bp.route("/nurse/vitals", methods=["POST"])
@role_required("nurse", "doctor")
def api_record_vitals():
    data = request.get_json(silent=True) or {}
    if not data.get("patient_id"):
        return jsonify({"error": "patient_id required"}), 400
    v = Vital(
        patient_id=data["patient_id"],
        recorded_by=current_user.id,
        blood_pressure=data.get("blood_pressure", "120/80"),
        pulse_bpm=data.get("pulse_bpm"),
        temperature_c=data.get("temperature_c"),
        spo2=data.get("spo2"),
    )
    db.session.add(v)
    db.session.commit()
    return jsonify({"id": v.id}), 201


@api_bp.route("/nurse/admissions/<int:adm_id>/discharge", methods=["POST"])
@role_required("nurse", "admin")
def api_discharge(adm_id: int):
    adm = db.session.get(Admission, adm_id)
    if not adm or adm.status != "admitted":
        return jsonify({"error": "Active admission not found"}), 404
    adm.status = "discharged"
    adm.discharged_at = utcnow()
    adm.bed.status = "available"
    db.session.commit()
    return jsonify({"id": adm.id, "status": "discharged"})


@api_bp.route("/lab/results", methods=["POST"])
@role_required("lab")
def api_publish_lab_result():
    data = request.get_json(silent=True) or {}
    order = db.session.get(LabOrder, data.get("lab_order_id"))
    result_value = str(data.get("result_value", "")).strip()
    if not order or not result_value or order.result:
        return jsonify({"error": "Valid open lab_order_id and result_value required"}), 400
    res = LabResult(lab_order_id=order.id, result_value=result_value, is_abnormal=bool(data.get("is_abnormal")))
    order.status = "completed"
    db.session.add(res)
    db.session.commit()
    return jsonify({"id": res.id}), 201


@api_bp.route("/billing/invoices", methods=["POST"])
@role_required("billing", "admin")
def api_create_invoice():
    data = request.get_json(silent=True) or {}
    patient_id = data.get("patient_id")
    unit_price = Decimal(str(data.get("unit_price", 500)))
    qty = int(data.get("quantity", 1))
    if not patient_id or qty <= 0:
        return jsonify({"error": "Valid patient_id and quantity required"}), 400
    subtotal = unit_price * qty
    tax = (subtotal * Decimal("0.05")).quantize(Decimal("0.01"))
    total = subtotal + tax
    inv = Invoice(
        invoice_number=f"INV-{Invoice.query.count() + 1:05d}",
        patient_id=patient_id,
        subtotal=subtotal,
        tax_amount=tax,
        total_amount=total,
        status="pending",
    )
    db.session.add(inv)
    db.session.flush()
    db.session.add(
        InvoiceItem(
            invoice_id=inv.id,
            category=str(data.get("category", "consultation")),
            description=str(data.get("description", "Hospital Service")),
            quantity=qty,
            unit_price=unit_price,
            line_total=subtotal,
        )
    )
    db.session.commit()
    return jsonify({"id": inv.id, "invoice_number": inv.invoice_number, "total": float(inv.total_amount)}), 201


@api_bp.route("/billing/payments", methods=["POST"])
@role_required("billing", "admin")
def api_record_payment():
    data = request.get_json(silent=True) or {}
    inv = db.session.get(Invoice, data.get("invoice_id"))
    amount = Decimal(str(data.get("amount", 0)))
    if not inv or amount <= 0:
        return jsonify({"error": "Valid invoice_id and positive amount required"}), 400
    db.session.add(Payment(invoice_id=inv.id, amount=amount, method=str(data.get("method", "cash"))))
    inv.paid_amount = Decimal(str(inv.paid_amount)) + amount
    inv.status = "paid" if inv.paid_amount >= inv.total_amount else "partial"
    db.session.commit()
    return jsonify({"id": inv.id, "status": inv.status, "paid_amount": float(inv.paid_amount)})


@api_bp.route("/pharmacy/medicines", methods=["POST"])
@role_required("pharmacy", "admin")
def api_add_medicine():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    batch = str(data.get("batch_number", "")).strip()
    expiry = date.fromisoformat(data["expiry_date"])
    qty = int(data.get("stock_qty", 0))
    if not name or not batch:
        return jsonify({"error": "name and batch_number required"}), 400
    med = Medicine(name=name, batch_number=batch, expiry_date=expiry, stock_qty=qty, unit_price=data.get("unit_price", 10))
    db.session.add(med)
    db.session.flush()
    db.session.add(StockTransaction(medicine_id=med.id, change_qty=qty, transaction_type="in", notes="API Stock In"))
    db.session.commit()
    return jsonify({"id": med.id}), 201


@api_bp.route("/pharmacy/prescriptions/<int:rx_id>/dispense", methods=["POST"])
@role_required("pharmacy")
def api_dispense_rx(rx_id: int):
    rx = db.session.get(Prescription, rx_id)
    if not rx or rx.status != "pending":
        return jsonify({"error": "Pending prescription not found"}), 404
    for item in rx.items:
        med = db.session.get(Medicine, item.medicine_id) if item.medicine_id else None
        if not med or med.stock_qty < item.quantity:
            db.session.rollback()
            return jsonify({"error": f"Insufficient stock for {item.medicine_name}"}), 400
        med.stock_qty -= item.quantity
        db.session.add(StockTransaction(medicine_id=med.id, change_qty=-item.quantity, transaction_type="dispense", notes=f"Rx #{rx.id}"))
    rx.status = "dispensed"
    db.session.commit()
    return jsonify({"id": rx.id, "status": "dispensed"})


@api_bp.route("/records/upload", methods=["POST"])
@role_required("doctor", "lab", "nurse", "admin")
def api_upload_record():
    patient_id = request.form.get("patient_id", type=int)
    title = request.form.get("title", "Medical Document").strip()
    file = request.files.get("file")
    if not patient_id or not file:
        return jsonify({"error": "patient_id and file required"}), 400
    try:
        upload_dir = os.path.join(current_app.static_folder or "static", "uploads")
        saved = save_validated_upload(file, upload_dir)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    rec = MedicalRecord(patient_id=patient_id, title=title, attachment_path=saved)
    db.session.add(rec)
    db.session.commit()
    return jsonify({"id": rec.id, "filename": saved}), 201


@api_bp.route("/operations/snapshot")
@login_required
def operations_snapshot():
    """Unified role-aware operational snapshot for all modules."""
    return jsonify(
        {
            "role": current_user.role,
            "patients": [{"id": p.id, "full_name": p.full_name, "patient_code": p.patient_code} for p in Patient.query.all()],
            "lab_tests": [{"id": t.id, "name": t.name} for t in LabTest.query.all()],
            "beds": [{"id": b.id, "bed_number": b.bed_number, "ward": b.ward.name, "status": b.status} for b in Bed.query.all()],
            "admissions": [
                {"id": a.id, "patient": a.patient.full_name, "bed": a.bed.bed_number, "status": a.status}
                for a in Admission.query.order_by(Admission.id.desc()).limit(20).all()
            ],
            "lab_orders": [
                {
                    "id": o.id,
                    "patient": o.patient.full_name,
                    "test": o.lab_test.name,
                    "status": o.status,
                    "result": o.result.result_value if o.result else None,
                }
                for o in LabOrder.query.order_by(LabOrder.id.desc()).limit(20).all()
            ],
            "invoices": [
                {
                    "id": i.id,
                    "invoice_number": i.invoice_number,
                    "patient": i.patient.full_name,
                    "total": float(i.total_amount),
                    "paid": float(i.paid_amount),
                    "status": i.status,
                }
                for i in Invoice.query.order_by(Invoice.id.desc()).limit(20).all()
            ],
            "medicines": [
                {
                    "id": m.id,
                    "name": m.name,
                    "batch": m.batch_number,
                    "expiry": str(m.expiry_date),
                    "stock_qty": m.stock_qty,
                    "reorder_level": m.reorder_level,
                }
                for m in Medicine.query.all()
            ],
            "prescriptions": [
                {"id": rx.id, "patient": rx.patient.full_name, "status": rx.status}
                for rx in Prescription.query.order_by(Prescription.id.desc()).limit(20).all()
            ],
            "consultations": [
                {"id": c.id, "patient": c.patient.full_name, "diagnosis": c.diagnosis, "notes": c.notes}
                for c in Consultation.query.order_by(Consultation.id.desc()).limit(20).all()
            ],
            "vitals": [
                {"id": v.id, "patient": v.patient.full_name, "bp": v.blood_pressure, "pulse": v.pulse_bpm, "spo2": v.spo2}
                for v in Vital.query.order_by(Vital.id.desc()).limit(20).all()
            ],
        }
    )
