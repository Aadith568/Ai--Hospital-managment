from functools import wraps
from flask import abort
from flask_login import current_user, login_required


def role_required(*allowed_roles: str):
    """Restrict route access to authenticated users with one of the allowed roles."""

    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role not in allowed_roles:
                abort(403)
            return view_func(*args, **kwargs)

        return wrapped

    return decorator
