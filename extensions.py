from hmac import compare_digest

from flask_login import LoginManager
from flask_mail import Mail
from flask_migrate import Migrate
from flask_socketio import SocketIO
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
mail = Mail()
csrf = CSRFProtect()
socketio = SocketIO()

login_manager.login_view = "auth.login"
login_manager.login_message_category = "warning"


@login_manager.user_loader
def load_user(session_id: str):
    """Reject stale cookies even if a database reuses an account ID."""
    from app.models import User

    user_id, separator, _ = session_id.partition(":")
    if not separator or not user_id.isascii() or not user_id.isdecimal():
        return None
    user = db.session.get(User, int(user_id))
    if user and user.is_active and compare_digest(user.get_id().encode(), session_id.encode()):
        return user
    return None
