from tests.conftest import create_user


def test_patient_registration_and_login(client):
    resp = client.post(
        "/register",
        data={
            "full_name": "Alice Patient",
            "email": "alice@example.com",
            "phone": "9876543210",
            "password": "Password123",
        },
        follow_redirects=False,
    )
    assert resp.status_code == 302

    login_resp = client.post(
        "/login",
        data={"email": "alice@example.com", "password": "Password123"},
        follow_redirects=False,
    )
    assert login_resp.status_code == 302
    assert "/patient/dashboard" in login_resp.headers["Location"]


def test_account_lockout_after_five_failures(client, app):
    with app.app_context():
        create_user("lock@example.com", "Correct123", "patient")

    for _ in range(5):
        resp = client.post("/login", data={"email": "lock@example.com", "password": "WrongPassword"})
        assert resp.status_code == 401

    locked_resp = client.post("/login", data={"email": "lock@example.com", "password": "Correct123"})
    assert locked_resp.status_code == 423
