from tests.conftest import create_user


def test_rbac_blocks_patient_from_admin_and_billing(client, app):
    with app.app_context():
        create_user("pt@example.com", "Pass123", "patient")

    client.post("/login", data={"email": "pt@example.com", "password": "Pass123"})
    assert client.get("/admin/").status_code == 403
    assert client.get("/billing/dashboard").status_code == 403
    assert client.get("/pharmacy/").status_code == 403
    assert client.get("/patient/dashboard").status_code == 200
