from datetime import date, time, timedelta
from app.models import (
    Admission,
    Appointment,
    Bed,
    Consultation,
    Department,
    Doctor,
    InsuranceProvider,
    Invoice,
    InvoiceItem,
    LabOrder,
    LabTest,
    Medicine,
    Patient,
    Prescription,
    PrescriptionItem,
    Supplier,
    User,
    Ward,
)
from extensions import db
from tests.conftest import create_user


def _seed_full_hospital():
    admin = create_user("admin@test.local", "Pass123", "admin", "Admin User")
    doc_u = create_user("doc@test.local", "Pass123", "doctor", "Dr. Test")
    pt_u = create_user("pt@test.local", "Pass123", "patient", "Patient Test")
    create_user("rec@test.local", "Pass123", "receptionist", "Rec Test")
    create_user("nurse@test.local", "Pass123", "nurse", "Nurse Test")
    create_user("lab@test.local", "Pass123", "lab", "Lab Test")
    create_user("bill@test.local", "Pass123", "billing", "Bill Test")
    create_user("pharm@test.local", "Pass123", "pharmacy", "Pharm Test")

    dept = Department(name="Cardiology", description="Heart care")
    db.session.add(dept)
    db.session.flush()

    doc = Doctor.query.filter_by(user_id=doc_u.id).first()
    doc.department_id = dept.id
    pt = Patient.query.filter_by(user_id=pt_u.id).first()

    ward = Ward(name="ICU", ward_type="Critical", daily_rate=5000.0)
    db.session.add(ward)
    db.session.flush()
    bed1 = Bed(ward_id=ward.id, bed_number="ICU-01", status="occupied")
    bed2 = Bed(ward_id=ward.id, bed_number="ICU-02", status="available")
    db.session.add_all([bed1, bed2])
    db.session.flush()

    adm = Admission(patient_id=pt.id, bed_id=bed1.id, attending_doctor_id=doc.id, status="admitted")
    db.session.add(adm)

    appt = Appointment(
        patient_id=pt.id,
        doctor_id=doc.id,
        appointment_date=date.today(),
        appointment_time=time(10, 0),
        token_number=1,
        status="scheduled",
    )
    db.session.add(appt)
    db.session.flush()

    cons = Consultation(appointment_id=appt.id, patient_id=pt.id, doctor_id=doc.id, diagnosis="Viral Fever", notes="Rest")
    db.session.add(cons)

    med = Medicine(
        name="Paracetamol",
        batch_number="B-101",
        expiry_date=date.today() + timedelta(days=15),
        stock_qty=5,
        reorder_level=10,
        unit_price=10.0,
    )
    db.session.add(med)
    db.session.flush()

    rx = Prescription(patient_id=pt.id, doctor_id=doc.id, status="pending")
    db.session.add(rx)
    db.session.flush()
    db.session.add(PrescriptionItem(prescription_id=rx.id, medicine_id=med.id, medicine_name=med.name, dosage="1-0-1", quantity=2))

    test = LabTest(name="CBC", category="Hematology", price=300.0, reference_range="4.5-11")
    db.session.add(test)
    db.session.flush()
    db.session.add(LabOrder(patient_id=pt.id, doctor_id=doc.id, lab_test_id=test.id, status="ordered"))

    inv = Invoice(invoice_number="INV-00001", patient_id=pt.id, subtotal=500, tax_amount=25, total_amount=525, status="pending")
    db.session.add(inv)
    db.session.flush()
    db.session.add(InvoiceItem(invoice_id=inv.id, category="consultation", description="Visit", quantity=1, unit_price=500, line_total=500))

    db.session.add(Supplier(name="MedSupply", phone="9000012345", email="s@med.local"))
    db.session.add(InsuranceProvider(name="HealthShield", contact_phone="1800123456"))
    db.session.commit()
    return admin


def _login(client, email: str):
    client.get("/logout")
    resp = client.post("/login", data={"email": email, "password": "Pass123"}, follow_redirects=False)
    assert resp.status_code == 302


def test_all_public_and_role_get_routes(client, app):
    with app.app_context():
        _seed_full_hospital()

    # Public routes
    for path in ("/", "/login", "/register", "/forgot-password"):
        assert client.get(path).status_code == 200, f"Failed GET {path}"

    # 404 handler
    assert client.get("/nonexistent-page-xyz").status_code == 404

    role_routes = [
        (
            "admin@test.local",
            [
                "/admin/",
                "/admin/doctors",
                "/admin/patients",
                "/admin/staff",
                "/admin/departments",
                "/admin/appointments",
                "/admin/wards",
                "/admin/users",
                "/admin/reports",
                "/admin/reports?export=csv",
                "/admin/audit-logs",
                "/admin/settings",
                "/ai/assistant",
                "/ai/analytics",
                "/ai/appointments",
                "/ai/reports",
                "/profile/password",
            ],
        ),
        (
            "doc@test.local",
            [
                "/doctor/dashboard",
                "/doctor/schedule",
                "/doctor/appointments",
                "/doctor/patients",
                "/doctor/consultations",
                "/doctor/prescriptions",
                "/doctor/lab-orders",
                "/doctor/profile",
            ],
        ),
        (
            "pt@test.local",
            [
                "/patient/dashboard",
                "/patient/appointments",
                "/patient/history",
                "/patient/prescriptions",
                "/patient/lab-reports",
                "/patient/billing",
                "/patient/invoices/1/pdf",
                "/patient/feedback",
                "/patient/profile",
            ],
        ),
        (
            "rec@test.local",
            [
                "/receptionist/dashboard",
                "/receptionist/patients",
                "/receptionist/appointments",
                "/receptionist/queue",
                "/receptionist/admissions",
            ],
        ),
        (
            "nurse@test.local",
            [
                "/nurse/dashboard",
                "/nurse/beds",
                "/nurse/admissions",
                "/nurse/vitals",
            ],
        ),
        (
            "lab@test.local",
            [
                "/lab/dashboard",
                "/lab/tests",
                "/lab/orders",
                "/lab/results",
            ],
        ),
        (
            "bill@test.local",
            [
                "/billing/dashboard",
                "/billing/invoices",
                "/billing/payments",
                "/billing/insurance",
                "/billing/refunds",
            ],
        ),
        (
            "pharm@test.local",
            [
                "/pharmacy/",
                "/pharmacy/medicines",
                "/pharmacy/prescriptions",
                "/pharmacy/alerts",
                "/pharmacy/suppliers",
                "/pharmacy/purchase-orders",
            ],
        ),
    ]

    for email, paths in role_routes:
        _login(client, email)
        for path in paths:
            resp = client.get(path)
            assert resp.status_code == 200, f"Failed GET {path} as {email}: got {resp.status_code}"


def test_end_to_end_post_workflows(client, app):
    with app.app_context():
        _seed_full_hospital()

    # Admin POSTs
    _login(client, "admin@test.local")
    assert client.post("/admin/departments", data={"name": "Neurology", "description": "Brain"}).status_code == 302
    assert client.post("/admin/settings", data={"hospital_name": "CarePoint Pro", "tax_rate_pct": "5", "slot_length_min": "15"}).status_code == 302
    assert client.post("/ai/assistant", data={"question": "Summarize bed occupancy for PAT-0001"}).status_code == 200

    # Doctor POSTs
    _login(client, "doc@test.local")
    assert client.post("/doctor/consultations", data={"patient_id": "1", "diagnosis": "Migraine", "notes": "Hydrate"}).status_code == 302
    assert client.post("/doctor/lab-orders", data={"patient_id": "1", "lab_test_id": "1"}).status_code == 302

    # Lab POSTs
    _login(client, "lab@test.local")
    assert client.post("/lab/orders", data={"order_id": "1", "status": "processing"}).status_code == 302
    assert client.post("/lab/results", data={"lab_order_id": "1", "result_value": "7.2", "notes": "Normal"}).status_code == 302

    # Nurse POSTs
    _login(client, "nurse@test.local")
    assert client.post("/nurse/vitals", data={"patient_id": "1", "blood_pressure": "120/80", "pulse_bpm": "72", "temperature_c": "36.8", "spo2": "99"}).status_code == 302
    assert client.post("/nurse/admissions", data={"discharge_id": "1"}).status_code == 302

    # Billing POSTs
    _login(client, "bill@test.local")
    assert client.post("/billing/payments", data={"invoice_id": "1", "amount": "525", "method": "upi"}).status_code == 302
    assert client.post("/billing/insurance", data={"invoice_id": "1", "provider_id": "1", "policy_number": "POL-99", "claim_amount": "525"}).status_code == 302
