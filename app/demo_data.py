from datetime import date, time, timedelta

from app.models import (
    Appointment, Bed, Department, Doctor, DoctorSchedule, Invoice, Medicine, Patient,
    SystemSetting, Ward,
)
from extensions import db


def seed_public_demo() -> None:
    """Add a fictional sample dataset once, without creating login accounts."""
    marker = "public_demo_dataset_v1"
    if SystemSetting.query.filter_by(setting_key=marker).first():
        return

    db.session.add(SystemSetting(setting_key=marker, setting_value="loaded"))
    db.session.flush()
    today = date.today()
    department = Department(name="Demo Outpatient Clinic")
    doctors = [
        Doctor(department=department, full_name="Dr. Mira Lane (Demo)", specialization="General Medicine"),
        Doctor(department=department, full_name="Dr. Rowan Park (Demo)", specialization="Cardiology"),
    ]
    patients = [
        Patient(patient_code=f"DEMO-{number:04d}", full_name=f"Demo Patient {number}", phone="2025550100")
        for number in range(1, 5)
    ]
    ward = Ward(name="Demo General Ward", daily_rate=250)
    db.session.add_all([department, ward, *doctors, *patients])
    db.session.add_all(Bed(ward=ward, bed_number=f"DEMO-{number:02d}") for number in range(1, 7))

    for doctor in doctors:
        for day in range(5):
            db.session.add(DoctorSchedule(
                doctor=doctor, day_of_week=day, start_time=time(9), end_time=time(16), slot_minutes=30,
            ))

    for index, patient in enumerate(patients):
        db.session.add(Appointment(
            patient=patient, doctor=doctors[index % len(doctors)],
            appointment_date=today - timedelta(days=index + 1), appointment_time=time(10),
            status="cancelled" if index == 0 else "completed", reason="Fictional demo appointment",
        ))
        db.session.add(Invoice(
            patient=patient, invoice_number=f"DEMO-INV-{index + 1:03d}", subtotal=80, total_amount=80,
        ))

    for name, batch, stock in (
        ("Paracetamol 500 mg (Demo)", "DEMO-PCM", 50),
        ("Oral rehydration salts (Demo)", "DEMO-ORS", 3),
        ("Cetirizine 10 mg (Demo)", "DEMO-CTZ", 7),
    ):
        db.session.add(Medicine(
            name=name, batch_number=batch, expiry_date=today + timedelta(days=180), stock_qty=stock,
        ))

    db.session.commit()
