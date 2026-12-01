import secrets
from datetime import timedelta
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from extensions import db
from app.models import PasswordReset, Patient, User
from app.models.core import utcnow
from app.utils.audit import log_audit
from app.utils.mailer import send_email_notification

auth_bp = Blueprint("auth", __name__)

ROLE_DASHBOARD_MAP = {
    "admin": "admin.dashboard",
    "doctor": "doctor.dashboard",
    "patient": "patient.dashboard",
    "receptionist": "receptionist.dashboard",
    "nurse": "nurse.dashboard",
    "lab": "lab.dashboard",
    "billing": "billing.dashboard",
    "pharmacy": "pharmacy.dashboard",
}


def _redirect_for_role(role: str):
    endpoint = ROLE_DASHBOARD_MAP.get(role, "main.index")
    return redirect(url_for(endpoint))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Unified login with account lockout and role-based dashboard redirect."""
    if current_user.is_authenticated:
        return _redirect_for_role(current_user.role)

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember"))

        user = User.query.filter_by(email=email).first()
        if not user:
            flash("Invalid email or password.", "danger")
            return render_template("login.html"), 401

        if not user.is_active:
            flash("Your account has been deactivated. Contact an administrator.", "danger")
            return render_template("login.html"), 403

        if user.locked_until and user.locked_until > utcnow():
            flash("Account temporarily locked due to repeated failed logins. Try again later.", "danger")
            return render_template("login.html"), 423

        if not user.check_password(password):
            user.failed_login_count += 1
            if user.failed_login_count >= 5:
                user.locked_until = utcnow() + timedelta(minutes=15)
                log_audit("account_locked", "user", user.id, "5 failed login attempts")
            db.session.commit()
            flash("Invalid email or password.", "danger")
            return render_template("login.html"), 401

        user.failed_login_count = 0
        user.locked_until = None
        login_user(user, remember=remember)
        log_audit("login", "user", user.id)
        db.session.commit()
        return _redirect_for_role(user.role)

    return render_template("login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Public patient self-registration."""
    if current_user.is_authenticated:
        return _redirect_for_role(current_user.role)

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        if not full_name or not email or not phone or len(password) < 6:
            flash("Please complete all required fields (password min 6 chars).", "warning")
            return render_template("register.html"), 400

        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "warning")
            return render_template("register.html"), 409

        user = User(email=email, full_name=full_name, role="patient", email_verified=False, is_active=True)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        code = f"PAT-{user.id:04d}"
        patient = Patient(user_id=user.id, patient_code=code, full_name=full_name, phone=phone)
        db.session.add(patient)

        token = secrets.token_urlsafe(24)
        db.session.add(PasswordReset(user_id=user.id, token=f"verify:{token}", expires_at=utcnow() + timedelta(days=1)))
        log_audit("register", "patient", patient.id, f"Registered {email}")
        db.session.commit()

        verify_url = url_for("auth.verify_email", token=token, _external=True)
        send_email_notification(email, "Verify your CarePoint account", f"Verify your email: {verify_url}")
        flash("Registration successful! Please sign in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html")


@auth_bp.route("/verify-email/<token>")
def verify_email(token: str):
    """Verify patient email address via token."""
    record = PasswordReset.query.filter_by(token=f"verify:{token}", used=False).first()
    if not record or record.expires_at < utcnow():
        flash("Verification link is invalid or expired.", "danger")
        return redirect(url_for("auth.login"))

    user = db.session.get(User, record.user_id)
    if user:
        user.email_verified = True
        record.used = True
        log_audit("verify_email", "user", user.id)
        db.session.commit()
    flash("Email verified successfully.", "success")
    return redirect(url_for("auth.login"))


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    """Request a password reset token."""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = User.query.filter_by(email=email).first()
        if user:
            token = secrets.token_urlsafe(24)
            db.session.add(PasswordReset(user_id=user.id, token=token, expires_at=utcnow() + timedelta(hours=1)))
            db.session.commit()
            reset_url = url_for("auth.reset_password", token=token, _external=True)
            send_email_notification(email, "CarePoint Password Reset", f"Reset your password: {reset_url}")
        flash("If that email exists, password reset instructions have been sent.", "info")
        return redirect(url_for("auth.login"))
    return render_template("forgot_password.html")


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token: str):
    """Complete password reset using a valid token."""
    record = PasswordReset.query.filter_by(token=token, used=False).first()
    if not record or record.expires_at < utcnow():
        flash("Reset link is invalid or expired.", "danger")
        return redirect(url_for("auth.forgot_password"))

    if request.method == "POST":
        new_password = request.form.get("password", "")
        if len(new_password) < 6:
            flash("Password must be at least 6 characters.", "warning")
            return render_template("reset_password.html", token=token), 400
        user = db.session.get(User, record.user_id)
        if user:
            user.set_password(new_password)
            user.failed_login_count = 0
            user.locked_until = None
            record.used = True
            log_audit("password_reset", "user", user.id)
            db.session.commit()
        flash("Password updated. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("reset_password.html", token=token)


@auth_bp.route("/profile/password", methods=["GET", "POST"])
@login_required
def change_password():
    """Allow any logged-in user to change their password."""
    if request.method == "POST":
        current_pw = request.form.get("current_password", "")
        new_pw = request.form.get("new_password", "")
        if not current_user.check_password(current_pw) or len(new_pw) < 6:
            flash("Current password is incorrect or new password is too short.", "danger")
            return render_template("profile_password.html"), 400
        current_user.set_password(new_pw)
        log_audit("change_password", "user", current_user.id)
        db.session.commit()
        flash("Password updated successfully.", "success")
        return _redirect_for_role(current_user.role)
    return render_template("profile_password.html")


@auth_bp.route("/logout")
@login_required
def logout():
    """Log out the current user."""
    log_audit("logout", "user", current_user.id)
    db.session.commit()
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.index"))
