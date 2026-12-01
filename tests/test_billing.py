from app.models import Invoice
from tests.conftest import create_user


def test_invoice_creation_payment_and_pdf(client, app):
    with app.app_context():
        create_user("bill@example.com", "Pass123", "billing")
        create_user("ptb@example.com", "Pass123", "patient", "Billing Patient")

    client.post("/login", data={"email": "bill@example.com", "password": "Pass123"})
    resp = client.post(
        "/billing/invoices",
        data={"patient_id": "1", "description": "Lab Panel", "unit_price": "1000", "tax_pct": "10"},
        follow_redirects=False,
    )
    assert resp.status_code == 302

    with app.app_context():
        inv = Invoice.query.first()
        assert inv is not None
        assert float(inv.total_amount) == 1100.00

    pdf_resp = client.get("/patient/invoices/1/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.mimetype == "application/pdf"
