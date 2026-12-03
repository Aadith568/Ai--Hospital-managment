import os

from app import create_app
from extensions import db

app = create_app("production")

if os.getenv("CAREPOINT_TIDB_URL"):
    with app.app_context():
        db.create_all()
    app.logger.info("TiDB database tables initialized")

    if os.getenv("CAREPOINT_SEED_PUBLIC_DEMO") == "1":
        from app.ai.service import answer_admin_question
        from app.demo_data import seed_public_demo

        with app.app_context():
            seed_public_demo()
            _, answer = answer_admin_question("Give me an operational overview")
            if all(label in answer for label in (
                "Registered patients:", "Appointments:", "Beds:",
                "Medicines at or below reorder level:", "Billing:",
            )):
                app.logger.warning("CarePoint demo data present; assistant overview passed")
            else:
                app.logger.error("CarePoint assistant overview check failed")
