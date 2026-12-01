import io
from datetime import date, timedelta
from tests.conftest import create_user


def test_api_health_auth_lockout_and_overview(client, app):
    with app.app_context():
        create_user("apiadmin@test.local", "Pass123", "admin", "API Admin")

    assert client.get("/api/health").status_code == 200
    assert client.get("/api/auth/me").get_json()["authenticated"] is False

    # Verify 5-attempt lockout on /api/auth/login
    for _ in range(5):
        assert client.post("/api/auth/login", json={"email": "apiadmin@test.local", "password": "Bad"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "apiadmin@test.local", "password": "Pass123"}).status_code == 423


def test_api_full_crud_and_upload_validation(client, app):
    with app.app_context():
        create_user("adm@test.local", "Pass123", "admin", "Admin")
        create_user("doc@test.local", "Pass123", "doctor", "Doc")
        create_user("pt@test.local", "Pass123", "patient", "Pat")

    client.post("/api/auth/login", json={"email": "adm@test.local", "password": "Pass123"})
    assert client.post("/api/admin/departments", json={"name": "Ortho"}).status_code == 201
    assert client.post("/api/admin/wards", json={"name": "General", "bed_count": 2}).status_code == 201
    assert client.post("/api/billing/invoices", json={"patient_id": 1, "unit_price": 400}).status_code == 201
    assert client.post("/api/billing/payments", json={"invoice_id": 1, "amount": 420, "method": "upi"}).status_code == 200
    assert client.post("/api/pharmacy/medicines", json={"name": "Zinc", "batch_number": "Z1", "expiry_date": str(date.today() + timedelta(days=60)), "stock_qty": 10}).status_code == 201

    # Upload validation: reject .exe, accept .pdf
    bad_upload = client.post("/api/records/upload", data={"patient_id": "1", "file": (io.BytesIO(b"MZ"), "evil.exe")}, content_type="multipart/form-data")
    assert bad_upload.status_code == 400

    good_upload = client.post("/api/records/upload", data={"patient_id": "1", "title": "Scan", "file": (io.BytesIO(b"%PDF-1.4"), "scan.pdf")}, content_type="multipart/form-data")
    assert good_upload.status_code == 201
