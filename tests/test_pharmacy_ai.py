from datetime import date, timedelta

from app.ai.deidentify import strip_pii
from app.models import Medicine, Prescription, PrescriptionItem
from extensions import db
from tests.conftest import create_user


def test_pharmacy_dispense_deducts_stock(client, app):
    with app.app_context():
        create_user("pharm@example.com", "Pass123", "pharmacy")
        create_user("docp@example.com", "Pass123", "doctor")
        create_user("ptp@example.com", "Pass123", "patient")
        med = Medicine(
            name="Paracetamol",
            batch_number="B1",
            expiry_date=date.today() + timedelta(days=90),
            stock_qty=20,
            reorder_level=5,
            unit_price=5.0,
        )
        db.session.add(med)
        db.session.flush()
        rx = Prescription(patient_id=1, doctor_id=1, status="pending")
        db.session.add(rx)
        db.session.flush()
        db.session.add(PrescriptionItem(prescription_id=rx.id, medicine_id=med.id, medicine_name="Paracetamol", dosage="1-0-1", quantity=6))
        db.session.commit()

    client.post("/login", data={"email": "pharm@example.com", "password": "Pass123"})
    resp = client.post("/pharmacy/prescriptions", data={"dispense_rx_id": "1"}, follow_redirects=False)
    assert resp.status_code == 302

    with app.app_context():
        assert Medicine.query.first().stock_qty == 14
        assert Prescription.query.first().status == "dispensed"


def test_ai_pii_stripping():
    raw = "Check patient PAT-0042 email john.doe@example.com phone 9876543210"
    cleaned = strip_pii(raw)
    assert "john.doe@example.com" not in cleaned
    assert "9876543210" not in cleaned
    assert "PAT-0042" not in cleaned
