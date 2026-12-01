from tests.conftest import create_user


def test_appointment_booking_and_conflict_prevention(client, app):
    with app.app_context():
        create_user("doc@example.com", "Pass123", "doctor", "Dr. One")
        create_user("p1@example.com", "Pass123", "patient", "Patient One")
        create_user("p2@example.com", "Pass123", "patient", "Patient Two")

    client.post("/login", data={"email": "p1@example.com", "password": "Pass123"})
    r1 = client.post(
        "/patient/appointments",
        data={"doctor_id": "1", "appointment_date": "2026-12-10", "appointment_time": "10:00", "reason": "Checkup"},
        follow_redirects=False,
    )
    assert r1.status_code == 302
    client.get("/logout")

    client.post("/login", data={"email": "p2@example.com", "password": "Pass123"})
    r2 = client.post(
        "/patient/appointments",
        data={"doctor_id": "1", "appointment_date": "2026-12-10", "appointment_time": "10:00", "reason": "Checkup"},
        follow_redirects=False,
    )
    assert r2.status_code == 409
