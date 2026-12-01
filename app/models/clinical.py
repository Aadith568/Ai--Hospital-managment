from extensions import db
from app.models.core import utcnow


class DoctorSchedule(db.Model):
    __tablename__ = "doctor_schedules"

    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="CASCADE"), nullable=False)
    day_of_week = db.Column(db.Integer, nullable=False)  # 0=Mon .. 6=Sun
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    slot_minutes = db.Column(db.Integer, nullable=False, default=20)

    doctor = db.relationship("Doctor", backref="schedules", lazy=True)


class DoctorLeave(db.Model):
    __tablename__ = "doctor_leaves"

    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="CASCADE"), nullable=False)
    leave_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.String(255), nullable=True)

    doctor = db.relationship("Doctor", backref="leaves", lazy=True)


class Appointment(db.Model):
    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="RESTRICT"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="RESTRICT"), nullable=False)
    appointment_date = db.Column(db.Date, nullable=False, index=True)
    appointment_time = db.Column(db.Time, nullable=False)
    status = db.Column(db.String(32), nullable=False, default="scheduled")
    token_number = db.Column(db.Integer, nullable=True)
    reason = db.Column(db.String(255), nullable=True)
    is_walk_in = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    patient = db.relationship("Patient", backref="appointments", lazy=True)
    doctor = db.relationship("Doctor", backref="appointments", lazy=True)


class Consultation(db.Model):
    __tablename__ = "consultations"

    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="RESTRICT"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="RESTRICT"), nullable=False)
    notes = db.Column(db.Text, nullable=False)
    diagnosis = db.Column(db.String(255), nullable=False)
    follow_up_date = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    patient = db.relationship("Patient", backref="consultations", lazy=True)
    doctor = db.relationship("Doctor", backref="consultations", lazy=True)
    appointment = db.relationship("Appointment", backref="consultation", lazy=True)


class Vital(db.Model):
    __tablename__ = "vitals"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="RESTRICT"), nullable=False)
    admission_id = db.Column(db.Integer, db.ForeignKey("admissions.id", ondelete="SET NULL"), nullable=True)
    recorded_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    blood_pressure = db.Column(db.String(20), nullable=True)
    pulse_bpm = db.Column(db.Integer, nullable=True)
    temperature_c = db.Column(db.Float, nullable=True)
    spo2 = db.Column(db.Integer, nullable=True)
    weight_kg = db.Column(db.Float, nullable=True)
    nursing_notes = db.Column(db.Text, nullable=True)
    recorded_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    patient = db.relationship("Patient", backref="vitals", lazy=True)


class MedicalRecord(db.Model):
    __tablename__ = "medical_records"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="RESTRICT"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    summary = db.Column(db.Text, nullable=True)
    attachment_path = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    patient = db.relationship("Patient", backref="medical_records", lazy=True)


class Allergy(db.Model):
    __tablename__ = "allergies"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    allergen = db.Column(db.String(120), nullable=False)
    severity = db.Column(db.String(32), nullable=False, default="moderate")
    reaction = db.Column(db.String(255), nullable=True)

    patient = db.relationship("Patient", backref="allergies", lazy=True)


class Prescription(db.Model):
    __tablename__ = "prescriptions"

    id = db.Column(db.Integer, primary_key=True)
    consultation_id = db.Column(db.Integer, db.ForeignKey("consultations.id", ondelete="SET NULL"), nullable=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="RESTRICT"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="RESTRICT"), nullable=False)
    status = db.Column(db.String(32), nullable=False, default="pending")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    patient = db.relationship("Patient", backref="prescriptions", lazy=True)
    doctor = db.relationship("Doctor", backref="prescriptions", lazy=True)
    items = db.relationship("PrescriptionItem", backref="prescription", cascade="all, delete-orphan", lazy=True)


class PrescriptionItem(db.Model):
    __tablename__ = "prescription_items"

    id = db.Column(db.Integer, primary_key=True)
    prescription_id = db.Column(db.Integer, db.ForeignKey("prescriptions.id", ondelete="CASCADE"), nullable=False)
    medicine_id = db.Column(db.Integer, db.ForeignKey("medicines.id", ondelete="SET NULL"), nullable=True)
    medicine_name = db.Column(db.String(150), nullable=False)
    dosage = db.Column(db.String(80), nullable=False)
    duration_days = db.Column(db.Integer, nullable=False, default=5)
    quantity = db.Column(db.Integer, nullable=False, default=1)
