from datetime import date, time, timedelta
import click
from flask import Flask

from extensions import db
from app.models import (
    Bed,
    Department,
    Doctor,
    DoctorSchedule,
    InsuranceProvider,
    LabTest,
    Medicine,
    Patient,
    Supplier,
    SystemSetting,
    User,
    Ward,
)


def register_cli_commands(app: Flask) -> None:
    """Register Flask CLI commands for admin/demo seeding."""

    @app.cli.command("init-db")
    def init_db() -> None:
        """Create missing tables without seeding accounts."""
        db.create_all()
        click.echo("Database tables initialized.")

    @app.cli.command("seed-admin")
    @click.option("--email", default="admin@carepoint.local", show_default=True)
    @click.option("--password", default="Admin@123", show_default=True)
    @click.option("--name", default="System Administrator", show_default=True)
    def seed_admin(email: str, password: str, name: str) -> None:
        """Create the initial Admin user if not already present."""
        db.create_all()
        existing = User.query.filter_by(email=email).first()
        if existing:
            click.echo(f"Admin user {email} already exists.")
            return
        admin = User(email=email, full_name=name, role="admin", email_verified=True, is_active=True)
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Created admin user: {email}")

    @app.cli.command("seed-demo")
    def seed_demo() -> None:
        """Populate sample departments, staff accounts, wards, lab tests, and medicines."""
        db.create_all()

        if not Department.query.first():
            depts = [
                Department(name="General Medicine", description="Primary care and internal medicine"),
                Department(name="Cardiology", description="Heart and vascular care"),
                Department(name="Pediatrics", description="Child and adolescent health"),
            ]
            db.session.add_all(depts)
            db.session.flush()

        role_accounts = [
            ("doctor@carepoint.local", "Dr. Aarav Sharma", "doctor"),
            ("patient@carepoint.local", "Riya Verma", "patient"),
            ("reception@carepoint.local", "Neha Gupta", "receptionist"),
            ("nurse@carepoint.local", "Priya Nair", "nurse"),
            ("lab@carepoint.local", "Karan Patel", "lab"),
            ("billing@carepoint.local", "Sonal Mehta", "billing"),
            ("pharmacy@carepoint.local", "Vikram Singh", "pharmacy"),
        ]
        created_users = {}
        for email, full_name, role in role_accounts:
            user = User.query.filter_by(email=email).first()
            if not user:
                user = User(email=email, full_name=full_name, role=role, email_verified=True, is_active=True)
                user.set_password("CarePoint@123")
                db.session.add(user)
                db.session.flush()
            created_users[role] = user

        if not Doctor.query.first():
            dept = Department.query.first()
            doc = Doctor(
                user_id=created_users["doctor"].id,
                department_id=dept.id if dept else None,
                full_name="Dr. Aarav Sharma",
                specialization="Internal Medicine",
                phone="9876543210",
                consultation_fee=600.00,
            )
            db.session.add(doc)
            db.session.flush()
            for day in range(5):
                db.session.add(
                    DoctorSchedule(
                        doctor_id=doc.id,
                        day_of_week=day,
                        start_time=time(9, 0),
                        end_time=time(17, 0),
                        slot_minutes=20,
                    )
                )

        if not Patient.query.first():
            db.session.add(
                Patient(
                    user_id=created_users["patient"].id,
                    patient_code="PAT-0001",
                    full_name="Riya Verma",
                    phone="9876500001",
                    gender="Female",
                    blood_group="O+",
                )
            )

        if not Ward.query.first():
            ward = Ward(name="General Ward A", ward_type="General", daily_rate=1500.00)
            db.session.add(ward)
            db.session.flush()
            for idx in range(1, 6):
                db.session.add(Bed(ward_id=ward.id, bed_number=f"G-{idx:02d}", status="available"))

        if not LabTest.query.first():
            db.session.add_all(
                [
                    LabTest(name="Complete Blood Count (CBC)", category="Hematology", price=350.00, reference_range="4.5-11.0 x10^9/L"),
                    LabTest(name="Fasting Blood Glucose", category="Biochemistry", price=250.00, reference_range="70-99 mg/dL"),
                ]
            )

        if not Medicine.query.first():
            db.session.add_all(
                [
                    Medicine(
                        name="Paracetamol 500mg",
                        batch_number="PCM-2026A",
                        expiry_date=date.today() + timedelta(days=365),
                        stock_qty=200,
                        reorder_level=30,
                        unit_price=5.00,
                    ),
                    Medicine(
                        name="Amoxicillin 250mg",
                        batch_number="AMX-2026B",
                        expiry_date=date.today() + timedelta(days=20),
                        stock_qty=8,
                        reorder_level=15,
                        unit_price=18.00,
                    ),
                ]
            )

        if not Supplier.query.first():
            db.session.add(Supplier(name="MedLife Distributors", phone="9000011111", email="orders@medlife.local"))

        if not InsuranceProvider.query.first():
            db.session.add(InsuranceProvider(name="CareShield Health Insurance", contact_phone="1800-111-222"))

        if not SystemSetting.query.first():
            db.session.add_all(
                [
                    SystemSetting(setting_key="hospital_name", setting_value="CarePoint Multi-Specialty Hospital"),
                    SystemSetting(setting_key="tax_rate_pct", setting_value="5.0"),
                    SystemSetting(setting_key="slot_length_min", setting_value="20"),
                ]
            )

        db.session.commit()
        click.echo("Demo data seeded successfully.")
