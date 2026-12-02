from app import create_app
from config import ProductionConfig
from extensions import db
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


def test_remember_cookie_recovers_database_account_after_restart(tmp_path, monkeypatch):
    database = (tmp_path / "accounts.db").as_posix()
    monkeypatch.setattr(ProductionConfig, "SQLALCHEMY_DATABASE_URI", f"sqlite:///{database}")
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", "stable-signing-key-for-test")
    monkeypatch.setenv("RUN_SCHEDULER", "0")

    first_app = create_app("production")
    with first_app.app_context():
        create_user("persistent@example.test", "PersistentTest123", "patient")
    https = "https://localhost"
    client = first_app.test_client()
    response = client.post(
        "/api/auth/login",
        json={"email": "persistent@example.test", "password": "PersistentTest123", "remember": True},
        base_url=https,
    )
    assert response.status_code == 200
    assert "password" not in response.get_json()["user"]
    remember = client.get_cookie("remember_token")
    assert remember and remember.secure and remember.http_only and remember.same_site == "Lax"

    restarted_client = create_app("production").test_client()
    restarted_client.set_cookie("remember_token", remember.value)
    account = restarted_client.get("/api/auth/me", base_url=https).get_json()
    assert account["authenticated"] is True
    assert account["user"]["email"] == "persistent@example.test"

    with first_app.app_context():
        db.drop_all()
        db.create_all()
        replacement = create_user("replacement@example.test", "PersistentTest123", "patient")
        assert replacement.id == account["user"]["id"]

    replacement_client = create_app("production").test_client()
    replacement_client.set_cookie("remember_token", remember.value)
    assert replacement_client.get("/api/auth/me", base_url=https).get_json()["authenticated"] is False
