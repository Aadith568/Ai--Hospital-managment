import os
from dotenv import load_dotenv
from flask import Flask

from config import CONFIG_MAP
from extensions import csrf, db, login_manager, mail, migrate, socketio


def create_app(config_name: str | None = None) -> Flask:
    """Application factory for the CarePoint Hospital Management System."""
    load_dotenv()

    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )

    env = config_name or os.getenv("FLASK_ENV", "development")
    app.config.from_object(CONFIG_MAP.get(env, CONFIG_MAP["development"]))

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    mail.init_app(app)
    csrf.init_app(app)
    allowed_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")
    socketio.init_app(app, cors_allowed_origins=[allowed_origin])

    from app.errors import register_error_handlers
    from app.cli import register_cli_commands
    from app.jobs.scheduler import init_scheduler

    from app.main.routes import main_bp
    from app.auth.routes import auth_bp
    from app.admin.routes import admin_bp
    from app.doctor.routes import doctor_bp
    from app.patient.routes import patient_bp
    from app.receptionist.routes import receptionist_bp
    from app.nurse.routes import nurse_bp
    from app.lab.routes import lab_bp
    from app.billing.routes import billing_bp
    from app.pharmacy.routes import pharmacy_bp
    from app.ai.routes import ai_bp
    from app.api.routes import api_bp

    csrf.exempt(api_bp)

    for bp in (
        main_bp,
        auth_bp,
        admin_bp,
        doctor_bp,
        patient_bp,
        receptionist_bp,
        nurse_bp,
        lab_bp,
        billing_bp,
        pharmacy_bp,
        ai_bp,
        api_bp,
    ):
        app.register_blueprint(bp)

    register_error_handlers(app)
    register_cli_commands(app)
    init_scheduler(app)

    if app.config.get("SQLALCHEMY_DATABASE_URI", "").startswith("sqlite:///"):
        with app.app_context():
            db.create_all()

    return app
