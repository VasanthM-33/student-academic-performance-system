"""
Reusable decorators for backend authorization.
Frontend hides buttons/links the user shouldn't see, but this is what
actually stops them from calling a route their role isn't allowed to use.
"""

from functools import wraps
from flask import abort, flash, redirect, url_for
from flask_login import current_user


def role_required(*allowed_roles):
    """Only let users whose role is in allowed_roles access this route."""
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("auth.login"))
            if current_user.role not in allowed_roles:
                flash("You don't have permission to access that page.", "error")
                abort(403)
            return view_func(*args, **kwargs)
        return wrapped
    return decorator
