import pytest

from app import create_app
from extensions import db
from app.models import Doctor, Patient, User


@pytest.fixture()
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def create_user(email: str, password: str, role: str, full_name: str = "Test User") -> User:
    u = User(email=email, full_name=full_name, role=role, email_verified=True, is_active=True)
    u.set_password(password)
    db.session.add(u)
    db.session.flush()
    if role == "patient":
        db.session.add(Patient(user_id=u.id, patient_code=f"PAT-{u.id:04d}", full_name=full_name, phone="9999999999"))
    elif role == "doctor":
        db.session.add(Doctor(user_id=u.id, full_name=full_name, specialization="General"))
    db.session.commit()
    return u
