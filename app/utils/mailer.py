from flask import current_app
from flask_mail import Message

from extensions import mail


def send_email_notification(recipient: str, subject: str, body: str) -> bool:
    """Send an SMTP email when mail server is configured; fail gracefully in dev."""
    if not recipient or not current_app.config.get("MAIL_USERNAME"):
        return False
    try:
        msg = Message(subject=subject, recipients=[recipient], body=body)
        mail.send(msg)
        return True
    except Exception:
        return False
