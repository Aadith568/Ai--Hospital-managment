from extensions import db
from app.models.core import utcnow


class LabTest(db.Model):
    __tablename__ = "lab_tests"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), unique=True, nullable=False)
    category = db.Column(db.String(80), nullable=False, default="General")
    price = db.Column(db.Numeric(10, 2), nullable=False, default=0.00)
    reference_range = db.Column(db.String(120), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)


class LabOrder(db.Model):
    __tablename__ = "lab_orders"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="RESTRICT"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="RESTRICT"), nullable=False)
    lab_test_id = db.Column(db.Integer, db.ForeignKey("lab_tests.id", ondelete="RESTRICT"), nullable=False)
    status = db.Column(db.String(32), nullable=False, default="ordered")
    ordered_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    patient = db.relationship("Patient", backref="lab_orders", lazy=True)
    doctor = db.relationship("Doctor", backref="lab_orders", lazy=True)
    lab_test = db.relationship("LabTest", backref="orders", lazy=True)


class LabResult(db.Model):
    __tablename__ = "lab_results"

    id = db.Column(db.Integer, primary_key=True)
    lab_order_id = db.Column(db.Integer, db.ForeignKey("lab_orders.id", ondelete="CASCADE"), nullable=False, unique=True)
    result_value = db.Column(db.String(120), nullable=False)
    is_abnormal = db.Column(db.Boolean, nullable=False, default=False)
    notes = db.Column(db.Text, nullable=True)
    report_file = db.Column(db.String(255), nullable=True)
    completed_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    order = db.relationship("LabOrder", backref=db.backref("result", uselist=False), lazy=True)


class Ward(db.Model):
    __tablename__ = "wards"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    ward_type = db.Column(db.String(50), nullable=False, default="General")
    daily_rate = db.Column(db.Numeric(10, 2), nullable=False, default=100.00)


class Bed(db.Model):
    __tablename__ = "beds"

    id = db.Column(db.Integer, primary_key=True)
    ward_id = db.Column(db.Integer, db.ForeignKey("wards.id", ondelete="CASCADE"), nullable=False)
    bed_number = db.Column(db.String(32), nullable=False)
    status = db.Column(db.String(32), nullable=False, default="available")

    ward = db.relationship("Ward", backref="beds", lazy=True)


class Admission(db.Model):
    __tablename__ = "admissions"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="RESTRICT"), nullable=False)
    bed_id = db.Column(db.Integer, db.ForeignKey("beds.id", ondelete="RESTRICT"), nullable=False)
    attending_doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="SET NULL"), nullable=True)
    status = db.Column(db.String(32), nullable=False, default="admitted")
    admitted_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    discharged_at = db.Column(db.DateTime, nullable=True)
    notes = db.Column(db.Text, nullable=True)

    patient = db.relationship("Patient", backref="admissions", lazy=True)
    bed = db.relationship("Bed", backref="admissions", lazy=True)
    attending_doctor = db.relationship("Doctor", backref="admissions", lazy=True)
